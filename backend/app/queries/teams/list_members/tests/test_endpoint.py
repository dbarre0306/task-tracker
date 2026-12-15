import uuid

import pytest
from httpx import AsyncClient, Response

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_teams")]


async def _create(c: AsyncClient, user: AuthedUser, name: str, slug: str) -> str:
    r = await c.post("/api/teams.create", json={"name": name, "slug": slug}, headers=user.headers)
    assert r.status_code == 200
    return str(r.json()["team"]["id"])


async def _join(team_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(team_id), role)
        await commit_session(session)


async def _list(c: AsyncClient, user: AuthedUser, team_id: str) -> Response:
    return await c.get("/api/teams.listMembers", params={"team_id": team_id}, headers=user.headers)


async def test_owner_lists_the_members_of_the_team(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    colleague = await register_and_login(db_client)
    team_id = await _create(db_client, owner, "Acme", "acme")
    await _join(team_id, colleague, Role.VIEWER)

    r = await _list(db_client, owner, team_id)

    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert [(m["user_id"], m["role"]) for m in body["members"]] == [
        (str(owner.id), "owner"),
        (str(colleague.id), "viewer"),
    ]
    assert set(body["members"][0]) == {
        "user_id",
        "email",
        "full_name",
        "role",
        "wip_limit",
        "open_tasks",
    }
    assert body["members"][0]["full_name"] == "Al"
    assert "@example.com" in body["members"][0]["email"]


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_every_member_may_list(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    team_id = await _create(db_client, owner, "Acme", "acme")
    await _join(team_id, other, role)

    r = await _list(db_client, other, team_id)

    assert r.status_code == 200
    assert [m["user_id"] for m in r.json()["members"]] == [str(owner.id), str(other.id)]


async def test_other_teams_members_are_not_listed(db_client: AsyncClient) -> None:
    a = await register_and_login(db_client)
    b = await register_and_login(db_client)
    team_a = await _create(db_client, a, "A", "team-a")
    await _create(db_client, b, "B", "team-b")

    r = await _list(db_client, a, team_a)

    assert [m["user_id"] for m in r.json()["members"]] == [str(a.id)]


async def test_non_member_and_unknown_team_are_identical_404s(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create(db_client, owner, "Acme", "acme")

    foreign = await _list(db_client, outsider, team_id)
    unknown = await _list(db_client, outsider, str(uuid.uuid4()))

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert foreign.json()["error"] == "not_found"


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.get("/api/teams.listMembers", params={"team_id": str(uuid.uuid4())})
    assert r.status_code == 401
    assert r.json()["error"] == "not_authed"


async def test_post_is_405(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    r = await db_client.post("/api/teams.listMembers", json={}, headers=user.headers)
    assert r.status_code == 405


async def test_missing_or_malformed_team_id_is_422(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    missing = await db_client.get("/api/teams.listMembers", headers=user.headers)
    malformed = await _list(db_client, user, "nope")
    assert missing.status_code == malformed.status_code == 422
    assert malformed.json()["error"] == "invalid_arguments"
