import uuid

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership, insert_webhook
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_comments")]


async def _create_team(c: AsyncClient, user: AuthedUser) -> str:
    r = await c.post(
        "/api/teams.create", json={"name": "Acme", "slug": "acme"}, headers=user.headers
    )
    assert r.status_code == 200
    return str(r.json()["team"]["id"])


async def _create_task(c: AsyncClient, user: AuthedUser, team_id: str) -> str:
    project = await c.post(
        "/api/projects.create",
        json={"team_id": team_id, "name": "Public API", "key": "API"},
        headers=user.headers,
    )
    assert project.status_code == 200
    task = await c.post(
        "/api/tasks.create",
        json={"project_id": project.json()["project"]["id"], "title": "Fix"},
        headers=user.headers,
    )
    assert task.status_code == 200
    return str(task.json()["task"]["id"])


async def _join(team_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(team_id), role)
        await commit_session(session)


async def _add(c: AsyncClient, user: AuthedUser, task_id: str, body: str = "Hi") -> Response:
    return await c.post(
        "/api/comments.add", json={"task_id": task_id, "body": body}, headers=user.headers
    )


async def _stored() -> list[tuple[str, str, str]]:
    """Every comment row as (task_id, author_id, body), oldest first."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text("SELECT task_id, author_id, body FROM comments ORDER BY created_at")
        )
        return [(str(t), str(a), b) for t, a, b in rows]


@pytest.mark.parametrize("role", list(Role))
async def test_every_member_may_comment(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    task_id = await _create_task(db_client, owner, team_id)
    member = owner
    if role is not Role.OWNER:
        member = await register_and_login(db_client)
        await _join(team_id, member, role)

    r = await _add(db_client, member, task_id, "  Looks good  ")

    assert r.status_code == 200
    comment = r.json()["comment"]
    assert (comment["task_id"], comment["author_id"], comment["body"]) == (
        task_id,
        str(member.id),
        "Looks good",
    )
    assert uuid.UUID(comment["id"])
    assert await _stored() == [(task_id, str(member.id), "Looks good")]


@pytest.mark.parametrize("body", ["", "   ", "x" * 10_001])
async def test_blank_or_too_long_body_is_422(db_client: AsyncClient, body: str) -> None:
    owner = await register_and_login(db_client)
    task_id = await _create_task(db_client, owner, await _create_team(db_client, owner))

    r = await _add(db_client, owner, task_id, body)

    assert r.status_code == 422
    assert [f["field"] for f in r.json()["details"]["fields"]] == ["body"]
    assert await _stored() == []


async def test_unknown_foreign_deleted_and_deleted_project_tasks_are_the_same_not_found(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    task_id = await _create_task(db_client, owner, team_id)

    unknown = await _add(db_client, owner, str(uuid.uuid4()))
    foreign = await _add(db_client, outsider, task_id)
    deleted = await db_client.post(
        "/api/projects.delete", json={"team_id": team_id, "key": "API"}, headers=owner.headers
    )
    assert deleted.status_code == 200
    in_deleted_project = await _add(db_client, owner, task_id)

    assert unknown.status_code == 404
    assert unknown.json() == foreign.json() == in_deleted_project.json()
    assert await _stored() == []


async def test_deleted_task_is_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    task_id = await _create_task(db_client, owner, await _create_team(db_client, owner))
    deleted = await db_client.post(
        "/api/tasks.delete", json={"task_id": task_id}, headers=owner.headers
    )
    assert deleted.status_code == 200

    r = await _add(db_client, owner, task_id)

    assert r.status_code == 404
    assert await _stored() == []


async def test_unknown_argument_is_422(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    task_id = await _create_task(db_client, owner, await _create_team(db_client, owner))

    r = await db_client.post(
        "/api/comments.add",
        json={"task_id": task_id, "body": "Hi", "author_id": str(uuid.uuid4())},
        headers=owner.headers,
    )

    assert r.status_code == 422
    assert await _stored() == []


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post("/api/comments.add", json={"task_id": str(uuid.uuid4()), "body": "Hi"})

    assert r.status_code == 401


async def test_get_is_not_allowed(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)

    r = await db_client.get(
        "/api/comments.add", params={"task_id": str(uuid.uuid4())}, headers=owner.headers
    )

    assert r.status_code == 405


async def test_adding_queues_a_comment_created_delivery(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    task_id = await _create_task(db_client, owner, team_id)
    async with get_sessionmaker()() as session:
        await insert_webhook(session, uuid.UUID(team_id), ["comment.created"])
        await commit_session(session)

    r = await _add(db_client, owner, task_id, "Looks good")

    async with get_sessionmaker()() as session:
        rows = (await session.execute(text("SELECT event, payload FROM webhook_deliveries"))).all()
    [(event, payload)] = rows
    assert event == "comment.created"
    assert payload["id"] == r.json()["comment"]["id"]
    assert (payload["task_id"], payload["task_key"], payload["body"]) == (
        task_id,
        "API-1",
        "Looks good",
    )


async def test_adding_is_audited_and_refusals_leave_no_entry(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    task_id = await _create_task(db_client, owner, team_id)

    refused = await _add(db_client, outsider, task_id)
    added = await _add(db_client, owner, task_id, "Looks good")

    assert (refused.status_code, added.status_code) == (404, 200)
    async with get_sessionmaker()() as session:
        rows = (
            await session.execute(
                text(
                    "SELECT action, actor_id, entity_id, changes FROM audit_log"
                    " WHERE team_id = :o AND entity_type = 'comment'"
                ),
                {"o": team_id},
            )
        ).all()
    assert [(a, str(actor), str(e), ch) for a, actor, e, ch in rows] == [
        (
            "comment.created",
            str(owner.id),
            added.json()["comment"]["id"],
            {"after": {"task": "API-1", "body": "Looks good"}},
        )
    ]
