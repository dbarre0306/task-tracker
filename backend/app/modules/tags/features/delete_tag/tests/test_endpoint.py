import uuid

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import (
    insert_membership,
    insert_project,
    insert_tag,
    insert_task,
    insert_webhook,
    tag_task,
)
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_tags")]


async def _create_team(c: AsyncClient, user: AuthedUser, slug: str = "acme") -> str:
    r = await c.post("/api/teams.create", json={"name": "Acme", "slug": slug}, headers=user.headers)
    assert r.status_code == 200
    return str(r.json()["team"]["id"])


async def _join(team_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(team_id), role)
        await commit_session(session)


async def _tags(team_id: str, *names: str) -> list[str]:
    async with get_sessionmaker()() as session:
        ids = [str((await insert_tag(session, uuid.UUID(team_id), name)).id) for name in names]
        await commit_session(session)
        return ids


async def _tasks_tagged(team_id: str, reporter: AuthedUser, *tag_sets: list[str]) -> list[str]:
    """One task per tag set, each with those tags."""
    async with get_sessionmaker()() as session:
        project = await insert_project(session, uuid.UUID(team_id))
        ids = []
        for number, tag_ids in enumerate(tag_sets, start=1):
            task = await insert_task(session, project.id, reporter.id, number)
            await tag_task(session, task.id, *(uuid.UUID(t) for t in tag_ids))
            ids.append(str(task.id))
        await commit_session(session)
        return ids


async def _delete(c: AsyncClient, user: AuthedUser, tag_id: str) -> Response:
    return await c.post("/api/tags.delete", json={"tag_id": tag_id}, headers=user.headers)


async def _one(sql: str, **params: object) -> list[tuple[object, ...]]:
    async with get_sessionmaker()() as session:
        return [tuple(row) for row in await session.execute(text(sql), params)]


async def test_owner_deletes_a_tag_and_it_leaves_every_task(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    bug, docs = await _tags(team_id, "Bug", "Docs")
    first, second = await _tasks_tagged(team_id, owner, [bug, docs], [bug])

    r = await _delete(db_client, owner, bug)

    assert r.status_code == 200
    assert r.json() == {"ok": True}
    assert await _one("SELECT id FROM tags WHERE id = :id", id=bug) == []
    links = await _one("SELECT task_id, tag_id FROM task_tags")
    assert [(str(t), str(g)) for t, g in links] == [(first, docs)]
    # The tasks themselves are untouched: same version, nothing audited for them.
    versions = await _one("SELECT version FROM tasks WHERE id IN (:a, :b)", a=first, b=second)
    assert versions == [(1,), (1,)]


async def test_delete_is_audited_and_sends_one_webhook(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    [bug] = await _tags(team_id, "Bug")
    await _tasks_tagged(team_id, owner, [bug], [bug])
    async with get_sessionmaker()() as session:
        await insert_webhook(session, uuid.UUID(team_id), ["tag.deleted", "task.updated"])
        await commit_session(session)

    await _delete(db_client, owner, bug)

    audit = await _one("SELECT action, entity_id, changes FROM audit_log WHERE entity_type = 'tag'")
    assert [(a, str(e), c) for a, e, c in audit] == [
        ("tag.deleted", bug, {"before": {"name": "Bug", "color": "red", "is_active": True}})
    ]
    [(event, payload)] = await _one("SELECT event, payload FROM webhook_deliveries")
    assert event == "tag.deleted"
    assert isinstance(payload, dict)
    assert (payload["id"], payload["name"]) == (bug, "Bug")


async def test_an_inactive_tag_can_be_deleted_too(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    async with get_sessionmaker()() as session:
        tag = await insert_tag(session, uuid.UUID(team_id), "Old", is_active=False)
        await commit_session(session)

    r = await _delete(db_client, owner, str(tag.id))

    assert r.status_code == 200


async def test_deleting_frees_the_name_and_a_place_under_the_cap(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    ids = await _tags(team_id, *(f"Tag {n}" for n in range(10)))

    await _delete(db_client, owner, ids[0])
    r = await db_client.post(
        "/api/tags.create",
        json={"team_id": team_id, "name": "Tag 0", "color": "red"},
        headers=owner.headers,
    )

    assert r.status_code == 200


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_delete(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    member = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _join(team_id, member, role)
    [bug] = await _tags(team_id, "Bug")

    r = await _delete(db_client, member, bug)

    assert r.status_code == 403
    assert await _one("SELECT id FROM tags") != []


async def test_a_foreign_tag_looks_the_same_as_a_missing_one(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    [bug] = await _tags(team_id, "Bug")

    foreign = await _delete(db_client, outsider, bug)
    missing = await _delete(db_client, outsider, str(uuid.uuid4()))

    assert foreign.status_code == missing.status_code == 404
    assert foreign.json() == missing.json()
    assert await _one("SELECT id FROM tags") != []


async def test_deleting_twice_is_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    [bug] = await _tags(team_id, "Bug")

    assert (await _delete(db_client, owner, bug)).status_code == 200
    assert (await _delete(db_client, owner, bug)).status_code == 404


async def test_malformed_id_is_422(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)

    r = await _delete(db_client, owner, "not-a-uuid")

    assert r.status_code == 422


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post("/api/tags.delete", json={"tag_id": str(uuid.uuid4())})

    assert r.status_code == 401
