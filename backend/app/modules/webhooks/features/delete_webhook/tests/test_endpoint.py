import uuid

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_webhooks")]

URL = "https://hooks.example.com/tracker"


async def _create_team(c: AsyncClient, user: AuthedUser) -> str:
    r = await c.post(
        "/api/teams.create", json={"name": "Acme", "slug": "acme"}, headers=user.headers
    )
    assert r.status_code == 200
    return str(r.json()["team"]["id"])


async def _register(c: AsyncClient, user: AuthedUser, team_id: str) -> str:
    r = await c.post(
        "/api/webhooks.register",
        json={"team_id": team_id, "url": URL, "events": ["task.created"]},
        headers=user.headers,
    )
    assert r.status_code == 200
    return str(r.json()["webhook"]["id"])


async def _delete(c: AsyncClient, user: AuthedUser, webhook_id: str) -> Response:
    return await c.post(
        "/api/webhooks.delete", json={"webhook_id": webhook_id}, headers=user.headers
    )


async def _list(c: AsyncClient, user: AuthedUser, team_id: str) -> list[str]:
    r = await c.get("/api/webhooks.list", params={"team_id": team_id}, headers=user.headers)
    return [h["id"] for h in r.json()["webhooks"]]


async def _sql(sql: str, **params: object) -> list[tuple[object, ...]]:
    """Rows of a committed-data query."""
    async with get_sessionmaker()() as session:
        return [tuple(r) for r in (await session.execute(text(sql), params)).all()]


async def _write(sql: str, **params: object) -> None:
    async with get_sessionmaker()() as session:
        await session.execute(text(sql), params)
        await commit_session(session)


async def test_owner_deletes_and_it_leaves_the_list(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)

    r = await _delete(db_client, owner, hook_id)

    assert r.status_code == 200
    assert r.json() == {"ok": True}
    assert await _list(db_client, owner, team_id) == []
    ((deleted_at,),) = await _sql("SELECT deleted_at FROM webhooks WHERE id = :i", i=hook_id)
    assert deleted_at is not None
    assert await _sql(
        "SELECT action FROM audit_log WHERE entity_id = :i ORDER BY created_at", i=hook_id
    ) == [("webhook.created",), ("webhook.deleted",)]


async def test_pending_deliveries_are_cancelled(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)
    await _write(
        "INSERT INTO webhook_deliveries (id, webhook_id, event, payload)"
        " VALUES (:d, :w, 'task.created', '{}')",
        d=str(uuid.uuid4()),
        w=hook_id,
    )

    await _delete(db_client, owner, hook_id)

    assert await _sql("SELECT status, last_error FROM webhook_deliveries") == [
        ("failed", "webhook deleted")
    ]


async def test_deleted_webhook_gets_no_new_deliveries(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)
    await _delete(db_client, owner, hook_id)
    project = await db_client.post(
        "/api/projects.create",
        json={"team_id": team_id, "key": "API", "name": "API"},
        headers=owner.headers,
    )
    assert project.status_code == 200

    created = await db_client.post(
        "/api/tasks.create",
        json={"project_id": project.json()["project"]["id"], "title": "After delete"},
        headers=owner.headers,
    )

    assert created.status_code == 200
    assert await _sql("SELECT count(*) FROM webhook_deliveries") == [(0,)]


async def test_deleting_twice_is_404(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)
    await _delete(db_client, owner, hook_id)

    r = await _delete(db_client, owner, hook_id)

    assert r.status_code == 404
    assert r.json()["error"] == "not_found"


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_delete(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    member = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)
    async with get_sessionmaker()() as session:
        await insert_membership(session, member.id, uuid.UUID(team_id), role)
        await commit_session(session)

    r = await _delete(db_client, member, hook_id)

    assert r.status_code == 403
    assert await _list(db_client, owner, team_id) == [hook_id]


async def test_another_teams_webhook_is_404(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)

    foreign = await _delete(db_client, outsider, hook_id)
    unknown = await _delete(db_client, outsider, str(uuid.uuid4()))

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
