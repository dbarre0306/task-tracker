import uuid

import pytest
from httpx import AsyncClient, Response

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_projects")]


async def _create_team(c: AsyncClient, user: AuthedUser, slug: str = "acme") -> str:
    r = await c.post("/api/teams.create", json={"name": "Acme", "slug": slug}, headers=user.headers)
    assert r.status_code == 200
    return str(r.json()["team"]["id"])


async def _join(team_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(team_id), role)
        await commit_session(session)


async def _create(c: AsyncClient, user: AuthedUser, team_id: str, key: str) -> None:
    r = await c.post(
        "/api/projects.create",
        json={"team_id": team_id, "name": f"Project {key}", "key": key},
        headers=user.headers,
    )
    assert r.status_code == 200


async def _list(c: AsyncClient, user: AuthedUser, team_id: str, **params: str | int) -> Response:
    return await c.get(
        "/api/projects.list", params={"team_id": team_id, **params}, headers=user.headers
    )


@pytest.mark.parametrize("role", [Role.OWNER, Role.CONTRIBUTOR, Role.VIEWER])
async def test_every_member_lists_the_projects_alphabetically(
    db_client: AsyncClient, role: Role
) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    for key in ("WEB", "API", "OPS"):
        await _create(db_client, owner, team_id, key)
    member = owner
    if role is not Role.OWNER:
        member = await register_and_login(db_client)
        await _join(team_id, member, role)

    r = await _list(db_client, member, team_id)

    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert [(p["key"], p["name"]) for p in body["projects"]] == [
        ("API", "Project API"),
        ("OPS", "Project OPS"),
        ("WEB", "Project WEB"),
    ]
    assert set(body["projects"][0]) == {"id", "team_id", "key", "name"}
    assert {p["team_id"] for p in body["projects"]} == {team_id}


async def test_search_sort_and_limit_shape_the_list(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    for key in ("EE", "BB", "DD", "AA", "CC"):
        await _create(db_client, owner, team_id, key)

    by_name = (await _list(db_client, owner, team_id, sort="name", dir="desc", limit=2)).json()
    searched = (await _list(db_client, owner, team_id, search="  project d ")).json()
    everything = (await _list(db_client, owner, team_id, limit=5)).json()

    assert ([p["key"] for p in by_name["projects"]], by_name["has_more"]) == (["EE", "DD"], True)
    assert [p["key"] for p in searched["projects"]] == ["DD"]
    assert everything["has_more"] is False


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}])
async def test_out_of_range_limit_is_422(db_client: AsyncClient, params: dict[str, int]) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _list(db_client, owner, team_id, **params)

    assert r.status_code == 422


@pytest.mark.parametrize(
    "params", [{"sort": "created_at"}, {"dir": "up"}, {"search": "x" * 201}, {"cursor": "abc"}]
)
async def test_bad_params_are_422(db_client: AsyncClient, params: dict[str, str]) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _list(db_client, owner, team_id, **params)

    assert r.status_code == 422


async def test_team_without_projects_lists_none(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _list(db_client, owner, team_id)

    assert r.status_code == 200
    assert r.json()["projects"] == []


async def test_other_teams_projects_are_not_listed(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    first_team = await _create_team(db_client, owner, "acme")
    second_team = await _create_team(db_client, owner, "globex")
    await _create(db_client, owner, first_team, "API")
    await _create(db_client, owner, second_team, "WEB")

    r = await _list(db_client, owner, first_team)

    assert [p["key"] for p in r.json()["projects"]] == ["API"]


async def test_non_member_and_unknown_team_are_identical_404s(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _create(db_client, owner, team_id, "API")

    foreign = await _list(db_client, outsider, team_id)
    unknown = await _list(db_client, outsider, str(uuid.uuid4()))

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert "projects" not in foreign.json()


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.get("/api/projects.list", params={"team_id": str(uuid.uuid4())})
    assert r.status_code == 401


async def test_post_is_405(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    r = await db_client.post("/api/projects.list", json={}, headers=user.headers)
    assert r.status_code == 405


async def test_missing_or_malformed_team_id_is_422(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    missing = await db_client.get("/api/projects.list", headers=user.headers)
    malformed = await _list(db_client, user, "nope")
    assert missing.status_code == malformed.status_code == 422


async def test_deleted_projects_drop_out_of_the_list(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    for key in ("API", "OPS", "WEB"):
        await _create(db_client, owner, team_id, key)
    deleted = await db_client.post(
        "/api/projects.delete", json={"team_id": team_id, "key": "OPS"}, headers=owner.headers
    )
    assert deleted.status_code == 200

    body = (await _list(db_client, owner, team_id, limit=2)).json()

    assert [p["key"] for p in body["projects"]] == ["API", "WEB"]
    assert body["has_more"] is False
