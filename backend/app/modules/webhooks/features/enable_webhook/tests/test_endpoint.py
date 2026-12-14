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


async def _enable(c: AsyncClient, user: AuthedUser, webhook_id: str) -> Response:
    return await c.post(
        "/api/webhooks.enable", json={"webhook_id": webhook_id}, headers=user.headers
    )


async def _sql(sql: str, **params: object) -> list[tuple[object, ...]]:
    async with get_sessionmaker()() as session:
        return [tuple(r) for r in (await session.execute(text(sql), params)).all()]


async def _write(sql: str, **params: object) -> None:
    async with get_sessionmaker()() as session:
        await session.execute(text(sql), params)
        await commit_session(session)


async def _disable(webhook_id: str) -> None:
    """What the worker leaves after three deliveries in a row failed."""
    await _write(
        "UPDATE webhooks SET is_active = false, disabled_at = now(),"
        " disabled_reason = '3 deliveries in a row failed', consecutive_failures = 3"
        " WHERE id = :i",
        i=webhook_id,
    )


async def test_owner_enables_and_deliveries_are_queued_again(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)
    await _disable(hook_id)

    r = await _enable(db_client, owner, hook_id)

    assert r.status_code == 200
    assert r.json() == {"ok": True}
    assert await _sql(
        "SELECT is_active, disabled_at, disabled_reason, consecutive_failures"
        " FROM webhooks WHERE id = :i",
        i=hook_id,
    ) == [(True, None, None, 0)]
    assert await _sql(
        "SELECT action FROM audit_log WHERE entity_id = :i ORDER BY created_at", i=hook_id
    ) == [("webhook.created",), ("webhook.enabled",)]

    project = await db_client.post(
        "/api/projects.create",
        json={"team_id": team_id, "key": "API", "name": "API"},
        headers=owner.headers,
    )
    await db_client.post(
        "/api/tasks.create",
        json={"project_id": project.json()["project"]["id"], "title": "After enable"},
        headers=owner.headers,
    )
    assert await _sql("SELECT event FROM webhook_deliveries WHERE webhook_id = :i", i=hook_id) == [
        ("task.created",)
    ]


async def test_enabling_an_active_webhook_is_ok_and_not_audited(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)

    r = await _enable(db_client, owner, hook_id)

    assert r.status_code == 200
    assert await _sql("SELECT action FROM audit_log WHERE entity_id = :i", i=hook_id) == [
        ("webhook.created",)
    ]


async def test_a_deleted_webhook_is_404(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)
    await db_client.post(
        "/api/webhooks.delete", json={"webhook_id": hook_id}, headers=owner.headers
    )

    r = await _enable(db_client, owner, hook_id)

    assert r.status_code == 404
    assert r.json()["error"] == "not_found"


async def test_a_contributor_is_refused(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    member = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)
    await _disable(hook_id)
    async with get_sessionmaker()() as session:
        await insert_membership(session, member.id, uuid.UUID(team_id), Role.CONTRIBUTOR)
        await commit_session(session)

    r = await _enable(db_client, member, hook_id)

    assert r.status_code == 403
    assert await _sql("SELECT is_active FROM webhooks WHERE id = :i", i=hook_id) == [(False,)]


async def test_another_teams_webhook_is_404(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)

    foreign = await _enable(db_client, outsider, hook_id)
    unknown = await _enable(db_client, outsider, str(uuid.uuid4()))

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
