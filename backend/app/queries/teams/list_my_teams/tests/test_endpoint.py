import pytest
from httpx import AsyncClient, Response

from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_teams")]


async def _create(c: AsyncClient, user: AuthedUser, name: str, slug: str) -> None:
    r = await c.post("/api/teams.create", json={"name": name, "slug": slug}, headers=user.headers)
    assert r.status_code == 200


async def _list(c: AsyncClient, user: AuthedUser, **params: str | int) -> Response:
    return await c.get("/api/teams.list", params=params, headers=user.headers)


async def test_lists_only_teams_the_caller_belongs_to(db_client: AsyncClient) -> None:
    a = await register_and_login(db_client)
    b = await register_and_login(db_client)
    await _create(db_client, a, "A One", "a-one")
    await _create(db_client, b, "B One", "b-one")

    r = await _list(db_client, a)

    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert [(o["slug"], o["role"]) for o in body["teams"]] == [("a-one", "owner")]
    assert body["response_metadata"] == {"next_cursor": ""}


async def test_orders_by_name(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    await _create(db_client, user, "Charlie", "charlie")
    await _create(db_client, user, "Alpha", "alpha")
    await _create(db_client, user, "Bravo", "bravo")

    r = await _list(db_client, user)

    assert [o["name"] for o in r.json()["teams"]] == ["Alpha", "Bravo", "Charlie"]


async def test_paginates_with_next_cursor(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    for name in ("Alpha", "Bravo", "Charlie"):
        await _create(db_client, user, name, name.lower())

    seen: list[str] = []
    cursor = ""
    for _ in range(5):
        r = await _list(db_client, user, limit=1, cursor=cursor)
        assert r.status_code == 200
        body = r.json()
        assert len(body["teams"]) == 1
        seen += [o["slug"] for o in body["teams"]]
        cursor = body["response_metadata"]["next_cursor"]
        if not cursor:
            break

    assert seen == ["alpha", "bravo", "charlie"]
    assert cursor == ""


async def test_empty_list_for_new_user(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    r = await _list(db_client, user)
    assert r.status_code == 200
    assert r.json()["teams"] == []
    assert r.json()["response_metadata"]["next_cursor"] == ""


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.get("/api/teams.list")
    assert r.status_code == 401
    assert r.json()["error"] == "not_authed"


async def test_post_is_405(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    r = await db_client.post("/api/teams.list", json={}, headers=user.headers)
    assert r.status_code == 405


@pytest.mark.parametrize("limit", [0, 101])
async def test_limit_out_of_range_is_422(db_client: AsyncClient, limit: int) -> None:
    user = await register_and_login(db_client)
    r = await _list(db_client, user, limit=limit)
    assert r.status_code == 422
    assert r.json()["error"] == "invalid_arguments"


async def test_unknown_query_argument_is_422(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    r = await _list(db_client, user, bogus=1)
    assert r.status_code == 422


@pytest.mark.parametrize("cursor", ["%%%garbage", "bm90LWpzb24"])
async def test_bad_cursor_is_rejected(db_client: AsyncClient, cursor: str) -> None:
    user = await register_and_login(db_client)
    r = await _list(db_client, user, cursor=cursor)
    assert 400 <= r.status_code < 500
    assert r.json()["error"] == "invalid_cursor"
