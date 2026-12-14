import uuid

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from app.config import get_settings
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


async def _join(team_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(team_id), role)
        await commit_session(session)


async def _register(
    c: AsyncClient,
    user: AuthedUser,
    team_id: str,
    url: str = URL,
    events: list[str] | None = None,
) -> Response:
    return await c.post(
        "/api/webhooks.register",
        json={"team_id": team_id, "url": url, "events": events or ["task.created"]},
        headers=user.headers,
    )


async def _stored() -> list[tuple[str, str, str, list[str]]]:
    async with get_sessionmaker()() as session:
        rows = await session.execute(text("SELECT team_id, url, secret, events FROM webhooks"))
        return [(str(o), u, s, list(e)) for o, u, s, e in rows]


async def _webhook_audit(team_id: str) -> list[tuple[str, dict[str, object]]]:
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text(
                "SELECT action, changes FROM audit_log"
                " WHERE team_id = :o AND entity_type = 'webhook'"
            ),
            {"o": team_id},
        )
        return [(a, changes) for a, changes in rows]


async def test_owner_registers_and_gets_the_secret_once(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _register(db_client, owner, team_id, events=["task.created", "comment.created"])

    assert r.status_code == 200
    body = r.json()
    hook = body["webhook"]
    assert (hook["team_id"], hook["url"]) == (team_id, URL)
    assert hook["events"] == ["task.created", "comment.created"]
    assert hook["is_active"] is True
    assert (hook["disabled_at"], hook["disabled_reason"]) == (None, None)
    assert "secret" not in hook
    assert await _stored() == [(team_id, URL, body["secret"], ["task.created", "comment.created"])]
    assert await _webhook_audit(team_id) == [
        ("webhook.created", {"after": {"url": URL, "events": ["task.created", "comment.created"]}})
    ]


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_register(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    member = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _join(team_id, member, role)

    r = await _register(db_client, member, team_id)

    assert r.status_code == 403
    assert await _stored() == []


async def test_non_member_gets_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _register(db_client, outsider, team_id)

    assert r.status_code == 404
    assert r.json()["error"] == "not_found"
    assert await _stored() == []


async def test_private_url_is_409_invalid_webhook_url(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _register(db_client, owner, team_id, url="https://169.254.169.254/latest")

    assert r.status_code == 409
    assert r.json()["error"] == "invalid_webhook_url"
    assert r.json()["message"] == "URL must not point to a private or reserved address."
    assert await _stored() == []


async def test_allowlisted_host_from_settings_is_accepted(
    db_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "webhook_allowed_hosts", ["webhook-receiver:8080"])
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _register(db_client, owner, team_id, url="http://webhook-receiver:8080/hook")

    assert r.status_code == 200


@pytest.mark.parametrize("events", [[], ["task.exploded"]])
async def test_no_or_unknown_events_are_422(db_client: AsyncClient, events: list[str]) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await db_client.post(
        "/api/webhooks.register",
        json={"team_id": team_id, "url": URL, "events": events},
        headers=owner.headers,
    )

    assert r.status_code == 422
    assert await _stored() == []


@pytest.mark.parametrize("url", ["", "   ", "https://example.com/" + "x" * 2048])
async def test_blank_or_long_url_is_422(db_client: AsyncClient, url: str) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _register(db_client, owner, team_id, url=url)

    assert r.status_code == 422


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post(
        "/api/webhooks.register",
        json={"team_id": str(uuid.uuid4()), "url": URL, "events": ["task.created"]},
    )
    assert r.status_code == 401
