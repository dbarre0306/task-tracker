import uuid

import pytest
from httpx import AsyncClient, Response

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership
from tests.helpers.http import AuthedUser, create_account, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_teams")]


async def _create(c: AsyncClient, user: AuthedUser) -> str:
    r = await c.post(
        "/api/teams.create", json={"name": "Acme", "slug": "acme"}, headers=user.headers
    )
    assert r.status_code == 200
    return str(r.json()["team"]["id"])


async def _join(team_id: str, user_id: uuid.UUID, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user_id, uuid.UUID(team_id), role)
        await commit_session(session)


async def _list(c: AsyncClient, user: AuthedUser, team_id: str, **params: str | int) -> Response:
    return await c.get(
        "/api/teams.listCandidates", params={"team_id": team_id, **params}, headers=user.headers
    )


async def test_owner_finds_workspace_people_who_are_not_members(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create(db_client, owner)
    tag = uuid.uuid4().hex[:8]  # other tests' users share the test workspace
    outside_id, outside_email = await create_account(full_name=f"Outside {tag}")
    member_id, _ = await create_account(full_name=f"Member {tag}")
    await _join(team_id, member_id, Role.VIEWER)

    r = await _list(db_client, owner, team_id, search=tag)

    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["candidates"] == [
        {"user_id": str(outside_id), "email": outside_email, "full_name": f"Outside {tag}"}
    ]
    assert body["has_more"] is False


async def test_the_owner_is_never_a_candidate(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create(db_client, owner)

    r = await _list(db_client, owner, team_id, limit=100)

    assert str(owner.id) not in [c["user_id"] for c in r.json()["candidates"]]


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_list(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    team_id = await _create(db_client, owner)
    await _join(team_id, other.id, role)

    r = await _list(db_client, other, team_id)

    assert r.status_code == 403
    assert r.json()["error"] == "permission_denied"
    assert "candidates" not in r.json()


async def test_non_member_and_unknown_team_are_identical_404s(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create(db_client, owner)

    foreign = await _list(db_client, outsider, team_id)
    unknown = await _list(db_client, outsider, str(uuid.uuid4()))

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.get("/api/teams.listCandidates", params={"team_id": str(uuid.uuid4())})
    assert r.status_code == 401


async def test_post_is_405(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    r = await db_client.post("/api/teams.listCandidates", json={}, headers=user.headers)
    assert r.status_code == 405


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"search": "x" * 201}])
async def test_out_of_range_arguments_are_422(
    db_client: AsyncClient, params: dict[str, str | int]
) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create(db_client, owner)
    assert (await _list(db_client, owner, team_id, **params)).status_code == 422
