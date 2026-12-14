import asyncio
import uuid
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership, insert_tag, insert_team, insert_webhook
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_tasks")]


async def _setup(c: AsyncClient) -> tuple[AuthedUser, str, dict[str, Any]]:
    """An owner, their team's id, and a fresh task ("Fix", version 1) in its project."""
    owner = await register_and_login(c)
    r = await c.post(
        "/api/teams.create", json={"name": "Acme", "slug": "acme"}, headers=owner.headers
    )
    team_id = str(r.json()["team"]["id"])
    r = await c.post(
        "/api/projects.create",
        json={"team_id": team_id, "name": "Public API", "key": "API"},
        headers=owner.headers,
    )
    project_id = r.json()["project"]["id"]
    r = await c.post(
        "/api/tasks.create", json={"project_id": project_id, "title": "Fix"}, headers=owner.headers
    )
    assert r.status_code == 200
    return owner, team_id, r.json()["task"]


async def _tags(team_id: str, *names: str, active: bool = True) -> list[str]:
    async with get_sessionmaker()() as session:
        ids = [
            str((await insert_tag(session, uuid.UUID(team_id), n, is_active=active)).id)
            for n in names
        ]
        await commit_session(session)
        return ids


async def _join(team_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(team_id), role)
        await commit_session(session)


async def _set(c: AsyncClient, user: AuthedUser, task_id: str, tag_ids: list[str]) -> Response:
    return await c.post(
        "/api/tasks.setTags", json={"task_id": task_id, "tag_ids": tag_ids}, headers=user.headers
    )


async def _stored(task_id: str) -> tuple[list[str], int]:
    """The task's tag ids (sorted) and its version, as stored."""
    async with get_sessionmaker()() as session:
        tags = await session.execute(
            text("SELECT tag_id FROM task_tags WHERE task_id = :t"), {"t": task_id}
        )
        version = await session.scalar(
            text("SELECT version FROM tasks WHERE id = :t"), {"t": task_id}
        )
        return sorted(str(t) for (t,) in tags), int(version)


async def test_sets_replaces_and_clears_the_tags(db_client: AsyncClient) -> None:
    owner, team_id, task = await _setup(db_client)
    bug, docs, ui = await _tags(team_id, "Bug", "Docs", "UI")

    first = await _set(db_client, owner, task["id"], [bug, docs, bug])
    second = await _set(db_client, owner, task["id"], [docs, ui])
    cleared = await _set(db_client, owner, task["id"], [])

    assert first.status_code == second.status_code == cleared.status_code == 200
    assert first.json()["task"]["tag_ids"] == sorted([bug, docs])
    assert (second.json()["task"]["tag_ids"], second.json()["task"]["version"]) == (
        sorted([docs, ui]),
        3,
    )
    assert cleared.json()["task"]["tag_ids"] == []
    assert await _stored(task["id"]) == ([], 4)


async def test_the_same_set_again_changes_nothing(db_client: AsyncClient) -> None:
    owner, team_id, task = await _setup(db_client)
    (bug,) = await _tags(team_id, "Bug")
    await _set(db_client, owner, task["id"], [bug])

    r = await _set(db_client, owner, task["id"], [bug])

    assert r.json()["task"]["version"] == 2
    assert await _stored(task["id"]) == ([bug], 2)


async def test_another_teams_tag_or_an_unknown_id_refuses_everything(
    db_client: AsyncClient,
) -> None:
    owner, team_id, task = await _setup(db_client)
    (bug,) = await _tags(team_id, "Bug")
    async with get_sessionmaker()() as session:
        other = await insert_team(session)
        foreign = str((await insert_tag(session, other.id, "Bug")).id)
        await commit_session(session)
    unknown = str(uuid.uuid4())

    r = await _set(db_client, owner, task["id"], [bug, foreign, unknown])

    assert r.status_code == 409
    assert r.json()["error"] == "unknown_tag"
    assert r.json()["details"] == {"tag_ids": sorted([foreign, unknown])}
    assert await _stored(task["id"]) == ([], 1)


async def test_an_inactive_tag_stays_but_cannot_be_added(db_client: AsyncClient) -> None:
    owner, team_id, task = await _setup(db_client)
    old, docs = await _tags(team_id, "Old", "Docs")
    await _set(db_client, owner, task["id"], [old])
    await db_client.post(
        "/api/tags.update", json={"tag_id": old, "is_active": False}, headers=owner.headers
    )
    (legacy,) = await _tags(team_id, "Legacy", active=False)

    kept = await _set(db_client, owner, task["id"], [old, docs])
    added = await _set(db_client, owner, task["id"], [old, docs, legacy])

    assert kept.status_code == 200
    assert added.status_code == 409
    assert added.json()["error"] == "tag_inactive"
    assert added.json()["details"] == {"tag_ids": [legacy]}
    assert await _stored(task["id"]) == (sorted([old, docs]), 3)


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_contributors_may_set_tags_and_viewers_may_not(
    db_client: AsyncClient, role: Role
) -> None:
    owner, team_id, task = await _setup(db_client)
    (bug,) = await _tags(team_id, "Bug")
    member = await register_and_login(db_client)
    await _join(team_id, member, role)

    r = await _set(db_client, member, task["id"], [bug])

    expected = 200 if role is Role.CONTRIBUTOR else 403
    assert r.status_code == expected
    assert await _stored(task["id"]) == (([bug], 2) if role is Role.CONTRIBUTOR else ([], 1))


async def test_unknown_foreign_and_deleted_tasks_are_the_same_not_found(
    db_client: AsyncClient,
) -> None:
    owner, _, task = await _setup(db_client)
    outsider = await register_and_login(db_client)

    unknown = await _set(db_client, owner, str(uuid.uuid4()), [])
    foreign = await _set(db_client, outsider, task["id"], [])
    await db_client.post("/api/tasks.delete", json={"task_id": task["id"]}, headers=owner.headers)
    of_deleted = await _set(db_client, owner, task["id"], [])

    assert unknown.status_code == 404
    assert unknown.json() == foreign.json() == of_deleted.json()


async def test_more_than_twenty_tags_is_422(db_client: AsyncClient) -> None:
    owner, _, task = await _setup(db_client)

    r = await _set(db_client, owner, task["id"], [str(uuid.uuid4()) for _ in range(21)])

    assert r.status_code == 422


async def test_requires_auth_and_post(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    body = {"task_id": str(uuid.uuid4()), "tag_ids": []}

    anonymous = await db_client.post("/api/tasks.setTags", json=body)
    by_get = await db_client.get("/api/tasks.setTags", params=body, headers=owner.headers)

    assert (anonymous.status_code, by_get.status_code) == (401, 405)


async def test_a_change_is_audited_and_queued_as_task_updated(db_client: AsyncClient) -> None:
    owner, team_id, task = await _setup(db_client)
    (bug,) = await _tags(team_id, "Bug")
    async with get_sessionmaker()() as session:
        await insert_webhook(session, uuid.UUID(team_id), ["task.updated"])
        await commit_session(session)

    await _set(db_client, owner, task["id"], [bug])
    await _set(db_client, owner, task["id"], [bug])  # no change: no second entry or event

    async with get_sessionmaker()() as session:
        audit = (
            await session.execute(
                text(
                    "SELECT changes FROM audit_log WHERE entity_type = 'task'"
                    " AND action = 'task.updated'"
                )
            )
        ).all()
        deliveries = (
            await session.execute(text("SELECT event, payload FROM webhook_deliveries"))
        ).all()
    assert [c for (c,) in audit] == [
        {"key": "API-1", "before": {"tag_ids": []}, "after": {"tag_ids": [bug]}}
    ]
    [(event, payload)] = deliveries
    assert (event, payload["tag_ids"], payload["version"]) == ("task.updated", [bug], 2)
    assert payload["changes"] == {"before": {"tag_ids": []}, "after": {"tag_ids": [bug]}}


async def test_concurrent_calls_apply_one_after_the_other(db_client: AsyncClient) -> None:
    owner, team_id, task = await _setup(db_client)
    bug, docs = await _tags(team_id, "Bug", "Docs")

    first, second = await asyncio.gather(
        _set(db_client, owner, task["id"], [bug]), _set(db_client, owner, task["id"], [docs])
    )

    assert first.status_code == second.status_code == 200
    tags, version = await _stored(task["id"])
    assert tags in ([bug], [docs])
    assert version == 3


async def test_a_tag_deleted_meanwhile_is_refused_or_removed_never_a_crash(
    db_client: AsyncClient,
) -> None:
    owner, team_id, task = await _setup(db_client)
    [bug] = await _tags(team_id, "Bug")

    tagged, deleted = await asyncio.gather(
        _set(db_client, owner, task["id"], [bug]),
        db_client.post("/api/tags.delete", json={"tag_id": bug}, headers=owner.headers),
    )

    assert deleted.status_code == 200
    # Either the tag went on first and the delete took it off, or the delete went first.
    assert tagged.status_code in (200, 409)
    if tagged.status_code == 409:
        assert tagged.json()["error"] == "unknown_tag"
    tags, _ = await _stored(task["id"])
    assert tags == []
