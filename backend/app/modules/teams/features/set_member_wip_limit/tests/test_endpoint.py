import uuid

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_teams")]


async def _team_with(c: AsyncClient, member_role: Role) -> tuple[AuthedUser, AuthedUser, str]:
    """An owner, another member with `member_role`, and their team's id."""
    owner = await register_and_login(c)
    other = await register_and_login(c)
    r = await c.post(
        "/api/teams.create", json={"name": "Acme", "slug": "acme"}, headers=owner.headers
    )
    team_id = str(r.json()["team"]["id"])
    async with get_sessionmaker()() as session:
        await insert_membership(session, other.id, uuid.UUID(team_id), member_role)
        await commit_session(session)
    return owner, other, team_id


async def _set(
    c: AsyncClient, actor: AuthedUser, team_id: str, user_id: uuid.UUID, limit: object
) -> Response:
    return await c.post(
        "/api/teams.setMemberWipLimit",
        json={"team_id": team_id, "user_id": str(user_id), "wip_limit": limit},
        headers=actor.headers,
    )


async def _limits(c: AsyncClient, actor: AuthedUser, team_id: str) -> dict[str, int | None]:
    r = await c.get("/api/teams.listMembers", params={"team_id": team_id}, headers=actor.headers)
    return {m["user_id"]: m["wip_limit"] for m in r.json()["members"]}


@pytest.mark.parametrize("limit", [1, 7, 99, None])
async def test_owner_sets_a_members_limit(db_client: AsyncClient, limit: int | None) -> None:
    owner, other, team_id = await _team_with(db_client, Role.CONTRIBUTOR)

    r = await _set(db_client, owner, team_id, other.id, limit)

    assert r.status_code == 200
    assert (r.json()["member"]["user_id"], r.json()["member"]["wip_limit"]) == (
        str(other.id),
        limit,
    )
    assert await _limits(db_client, owner, team_id) == {str(owner.id): 3, str(other.id): limit}


@pytest.mark.parametrize("limit", [0, -1, 100, "3x"])
async def test_out_of_range_limit_is_422(db_client: AsyncClient, limit: object) -> None:
    owner, other, team_id = await _team_with(db_client, Role.CONTRIBUTOR)

    r = await _set(db_client, owner, team_id, other.id, limit)

    assert r.status_code == 422
    assert await _limits(db_client, owner, team_id) == {str(owner.id): 3, str(other.id): 3}


async def test_the_limit_must_be_given_null_meaning_no_limit(db_client: AsyncClient) -> None:
    owner, other, team_id = await _team_with(db_client, Role.CONTRIBUTOR)

    r = await db_client.post(
        "/api/teams.setMemberWipLimit",
        json={"team_id": team_id, "user_id": str(other.id)},
        headers=owner.headers,
    )

    assert r.status_code == 422


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_set_limits(db_client: AsyncClient, role: Role) -> None:
    owner, other, team_id = await _team_with(db_client, role)

    r = await _set(db_client, other, team_id, other.id, None)

    assert (r.status_code, r.json()["error"]) == (403, "permission_denied")
    assert await _limits(db_client, owner, team_id) == {str(owner.id): 3, str(other.id): 3}


async def test_non_member_and_unknown_team_are_404(db_client: AsyncClient) -> None:
    owner, _, team_id = await _team_with(db_client, Role.CONTRIBUTOR)
    stranger = await register_and_login(db_client)

    not_member = await _set(db_client, owner, team_id, stranger.id, 2)
    unknown_team = await _set(db_client, owner, str(uuid.uuid4()), owner.id, 2)

    assert (not_member.status_code, unknown_team.status_code) == (404, 404)


async def test_a_change_is_audited(db_client: AsyncClient) -> None:
    owner, other, team_id = await _team_with(db_client, Role.CONTRIBUTOR)

    await _set(db_client, owner, team_id, other.id, 5)
    await _set(db_client, owner, team_id, other.id, 5)  # no change, no entry

    async with get_sessionmaker()() as session:
        rows = (
            await session.execute(
                text("SELECT changes FROM audit_log WHERE action = 'team.member_wip_limit_changed'")
            )
        ).scalars()
        assert list(rows) == [
            {"user_id": str(other.id), "before": {"wip_limit": 3}, "after": {"wip_limit": 5}}
        ]


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post(
        "/api/teams.setMemberWipLimit",
        json={"team_id": str(uuid.uuid4()), "user_id": str(uuid.uuid4()), "wip_limit": 2},
    )
    assert r.status_code == 401
