import uuid

import pytest
from httpx import AsyncClient, Response

from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_teams")]


async def _create(c: AsyncClient, user: AuthedUser, name: str, slug: str) -> str:
    r = await c.post("/api/teams.create", json={"name": name, "slug": slug}, headers=user.headers)
    assert r.status_code == 200
    return str(r.json()["team"]["id"])


async def _info(c: AsyncClient, user: AuthedUser, team_id: str) -> Response:
    return await c.get("/api/teams.info", params={"team_id": team_id}, headers=user.headers)


async def test_member_gets_the_team(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    team_id = await _create(db_client, user, "Acme", "acme")

    r = await _info(db_client, user, team_id)

    assert r.status_code == 200
    assert r.json() == {
        "ok": True,
        "team": {"id": team_id, "name": "Acme", "slug": "acme"},
    }


async def test_non_member_and_unknown_team_are_identical_404s(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create(db_client, owner, "Acme", "acme")

    foreign = await _info(db_client, outsider, team_id)
    unknown = await _info(db_client, outsider, str(uuid.uuid4()))

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert foreign.json()["error"] == "not_found"


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.get("/api/teams.info", params={"team_id": str(uuid.uuid4())})
    assert r.status_code == 401
    assert r.json()["error"] == "not_authed"


async def test_post_is_405(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    r = await db_client.post("/api/teams.info", json={}, headers=user.headers)
    assert r.status_code == 405


async def test_missing_or_malformed_team_id_is_422(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    missing = await db_client.get("/api/teams.info", headers=user.headers)
    malformed = await _info(db_client, user, "nope")
    assert missing.status_code == malformed.status_code == 422
    assert malformed.json()["error"] == "invalid_arguments"


async def test_unknown_query_argument_is_422(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    r = await db_client.get(
        "/api/teams.info", params={"team_id": str(uuid.uuid4()), "bogus": 1}, headers=user.headers
    )
    assert r.status_code == 422
