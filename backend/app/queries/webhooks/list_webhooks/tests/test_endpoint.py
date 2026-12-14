import pytest
from httpx import AsyncClient

from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_tasks")]

URL = "https://hooks.example.com/tracker"


async def _create_team(c: AsyncClient, user: AuthedUser) -> str:
    r = await c.post(
        "/api/teams.create", json={"name": "Acme", "slug": "acme"}, headers=user.headers
    )
    assert r.status_code == 200
    return str(r.json()["team"]["id"])


async def test_lists_registered_webhooks_without_their_secret(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    registered = await db_client.post(
        "/api/webhooks.register",
        json={"team_id": team_id, "url": URL, "events": ["task.created", "tag.deleted"]},
        headers=owner.headers,
    )
    secret = registered.json()["secret"]

    r = await db_client.get(
        "/api/webhooks.list", params={"team_id": team_id}, headers=owner.headers
    )

    assert r.status_code == 200
    body = r.json()
    (hook,) = body["webhooks"]
    assert hook["id"] == registered.json()["webhook"]["id"]
    assert (hook["url"], hook["events"]) == (URL, ["task.created", "tag.deleted"])
    assert (hook["is_active"], hook["consecutive_failures"]) == (True, 0)
    assert body["has_more"] is False
    assert "secret" not in hook
    assert secret not in r.text


async def test_non_member_gets_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await db_client.get(
        "/api/webhooks.list", params={"team_id": team_id}, headers=outsider.headers
    )

    assert r.status_code == 404


@pytest.mark.parametrize("limit", [0, 201])
async def test_limit_out_of_range_is_422(db_client: AsyncClient, limit: int) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await db_client.get(
        "/api/webhooks.list", params={"team_id": team_id, "limit": limit}, headers=owner.headers
    )

    assert r.status_code == 422


async def test_post_is_405(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)

    r = await db_client.post("/api/webhooks.list", json={}, headers=owner.headers)

    assert r.status_code == 405
