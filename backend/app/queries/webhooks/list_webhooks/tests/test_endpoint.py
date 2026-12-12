import pytest
from httpx import AsyncClient

from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_tasks")]

URL = "https://hooks.example.com/tracker"


async def _create_org(c: AsyncClient, user: AuthedUser) -> str:
    r = await c.post(
        "/api/orgs.create", json={"name": "Acme", "slug": "acme"}, headers=user.headers
    )
    assert r.status_code == 200
    return str(r.json()["org"]["id"])


async def test_lists_registered_webhooks_without_their_secret(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    registered = await db_client.post(
        "/api/webhooks.register",
        json={"org_id": org_id, "url": URL, "events": ["task.created", "tag.deleted"]},
        headers=owner.headers,
    )
    secret = registered.json()["secret"]

    r = await db_client.get("/api/webhooks.list", params={"org_id": org_id}, headers=owner.headers)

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
    org_id = await _create_org(db_client, owner)

    r = await db_client.get(
        "/api/webhooks.list", params={"org_id": org_id}, headers=outsider.headers
    )

    assert r.status_code == 404


@pytest.mark.parametrize("limit", [0, 201])
async def test_limit_out_of_range_is_422(db_client: AsyncClient, limit: int) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)

    r = await db_client.get(
        "/api/webhooks.list", params={"org_id": org_id, "limit": limit}, headers=owner.headers
    )

    assert r.status_code == 422


async def test_post_is_405(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)

    r = await db_client.post("/api/webhooks.list", json={}, headers=owner.headers)

    assert r.status_code == 405
