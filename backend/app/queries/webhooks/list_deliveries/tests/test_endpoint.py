import uuid

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_tasks")]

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


async def _queue(webhook_id: str, count: int) -> None:
    async with get_sessionmaker()() as session:
        for n in range(count):
            await session.execute(
                text(
                    "INSERT INTO webhook_deliveries (id, webhook_id, event, payload, created_at)"
                    " VALUES (:d, :w, 'task.created', '{}', now() + make_interval(secs => :n))"
                ),
                {"d": str(uuid.uuid4()), "w": webhook_id, "n": n},
            )
        await commit_session(session)


async def _deliveries(c: AsyncClient, user: AuthedUser, **params: str | int) -> Response:
    return await c.get("/api/webhooks.deliveries", params=params, headers=user.headers)


async def test_owner_pages_through_deliveries_newest_first(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)
    await _queue(hook_id, 3)

    first = await _deliveries(db_client, owner, webhook_id=hook_id, limit=2)
    cursor = first.json()["response_metadata"]["next_cursor"]
    second = await _deliveries(db_client, owner, webhook_id=hook_id, limit=2, cursor=cursor)

    assert first.status_code == 200
    page = first.json()["deliveries"]
    assert len(page) == 2
    assert page[0]["created_at"] > page[1]["created_at"]
    assert set(page[0]) == {
        "id",
        "event",
        "status",
        "attempts",
        "next_attempt_at",
        "last_error",
        "created_at",
        "updated_at",
    }
    assert (page[0]["status"], page[0]["attempts"]) == ("pending", 0)
    assert len(second.json()["deliveries"]) == 1
    assert second.json()["response_metadata"]["next_cursor"] == ""


async def test_an_invalid_cursor_is_409(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)

    r = await _deliveries(db_client, owner, webhook_id=hook_id, cursor="garbage")

    assert r.status_code == 409
    assert r.json()["error"] == "invalid_cursor"


async def test_a_deleted_webhooks_history_is_still_readable(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)
    await _queue(hook_id, 1)
    await db_client.post(
        "/api/webhooks.delete", json={"webhook_id": hook_id}, headers=owner.headers
    )

    r = await _deliveries(db_client, owner, webhook_id=hook_id)

    assert r.status_code == 200
    ((delivery),) = r.json()["deliveries"]
    assert (delivery["status"], delivery["last_error"]) == ("failed", "webhook deleted")


async def test_another_teams_webhook_is_404(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)

    foreign = await _deliveries(db_client, outsider, webhook_id=hook_id)
    unknown = await _deliveries(db_client, outsider, webhook_id=str(uuid.uuid4()))

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()


async def test_a_viewer_is_refused(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    viewer = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)
    async with get_sessionmaker()() as session:
        await insert_membership(session, viewer.id, uuid.UUID(team_id), Role.VIEWER)
        await commit_session(session)

    r = await _deliveries(db_client, viewer, webhook_id=hook_id)

    assert r.status_code == 403


async def test_limit_is_capped_at_100(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    hook_id = await _register(db_client, owner, team_id)

    r = await _deliveries(db_client, owner, webhook_id=hook_id, limit=101)

    assert r.status_code == 422
