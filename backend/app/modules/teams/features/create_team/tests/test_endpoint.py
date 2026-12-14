import uuid

import pytest
from httpx import AsyncClient

from tests.helpers.http import register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_teams")]


def _slug() -> str:
    return f"team-{uuid.uuid4().hex[:12]}"


async def test_create_returns_team_with_owner_role(db_client: AsyncClient) -> None:
    headers = (await register_and_login(db_client)).headers
    slug = _slug()
    r = await db_client.post(
        "/api/teams.create", json={"name": "Acme Inc", "slug": slug}, headers=headers
    )
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["team"]["name"] == "Acme Inc"
    assert body["team"]["slug"] == slug
    assert body["team"]["role"] == "owner"
    uuid.UUID(body["team"]["id"])


async def test_create_trims_name(db_client: AsyncClient) -> None:
    headers = (await register_and_login(db_client)).headers
    r = await db_client.post(
        "/api/teams.create", json={"name": "  Acme  ", "slug": _slug()}, headers=headers
    )
    assert r.status_code == 200
    assert r.json()["team"]["name"] == "Acme"


async def test_duplicate_slug_is_409_slug_taken(db_client: AsyncClient) -> None:
    headers = (await register_and_login(db_client)).headers
    slug = _slug()
    first = await db_client.post(
        "/api/teams.create", json={"name": "One", "slug": slug}, headers=headers
    )
    assert first.status_code == 200
    second = await db_client.post(
        "/api/teams.create", json={"name": "Two", "slug": slug}, headers=headers
    )
    assert second.status_code == 409
    assert second.json()["ok"] is False
    assert second.json()["error"] == "slug_taken"


@pytest.mark.parametrize(
    "slug",
    ["ab", "a" * 41, "Acme", "has_underscore", "-lead", "trail-", "dou--ble", "has space", ""],
)
async def test_bad_slug_is_422(db_client: AsyncClient, slug: str) -> None:
    headers = (await register_and_login(db_client)).headers
    r = await db_client.post(
        "/api/teams.create", json={"name": "Acme", "slug": slug}, headers=headers
    )
    assert r.status_code == 422
    assert r.json()["error"] == "invalid_arguments"


@pytest.mark.parametrize("name", ["", "   ", "x" * 81])
async def test_bad_name_is_422(db_client: AsyncClient, name: str) -> None:
    headers = (await register_and_login(db_client)).headers
    r = await db_client.post(
        "/api/teams.create", json={"name": name, "slug": _slug()}, headers=headers
    )
    assert r.status_code == 422
    assert r.json()["error"] == "invalid_arguments"


async def test_unknown_field_is_422(db_client: AsyncClient) -> None:
    headers = (await register_and_login(db_client)).headers
    r = await db_client.post(
        "/api/teams.create", json={"name": "Acme", "slug": _slug(), "x": 1}, headers=headers
    )
    assert r.status_code == 422


async def test_without_bearer_is_401(db_client: AsyncClient) -> None:
    r = await db_client.post("/api/teams.create", json={"name": "Acme", "slug": _slug()})
    assert r.status_code == 401
    assert r.json()["error"] == "not_authed"


async def test_get_is_405(db_client: AsyncClient) -> None:
    r = await db_client.get("/api/teams.create")
    assert r.status_code == 405
