import uuid

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from app.modules.teams.persistence.repositories import SqlMembershipRepository
from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.factories import make_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_teams")]


async def _create(c: AsyncClient, user: AuthedUser, name: str, slug: str) -> str:
    r = await c.post("/api/teams.create", json={"name": name, "slug": slug}, headers=user.headers)
    assert r.status_code == 200
    return str(r.json()["team"]["id"])


async def _add(
    c: AsyncClient, actor: AuthedUser, team_id: str, user_id: object, role: str = "contributor"
) -> Response:
    return await c.post(
        "/api/teams.addMember",
        json={"team_id": team_id, "user_id": str(user_id), "role": role},
        headers=actor.headers,
    )


async def _join(team_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await SqlMembershipRepository(session).add(
            make_membership(user.id, uuid.UUID(team_id), role)
        )
        await commit_session(session)


async def _member_audit(team_id: str) -> list[tuple[str, str, dict[str, object]]]:
    """The team's membership audit entries as (action, actor_id, changes), oldest first."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text(
                "SELECT action, actor_id, changes FROM audit_log"
                " WHERE team_id = :o AND action LIKE 'team.member_%' ORDER BY created_at, id"
            ),
            {"o": team_id},
        )
        return [(a, str(actor), changes) for a, actor, changes in rows]


@pytest.mark.parametrize("role", ["owner", "contributor", "viewer"])
async def test_owner_adds_an_existing_user_with_the_chosen_role(
    db_client: AsyncClient, role: str
) -> None:
    owner = await register_and_login(db_client)
    newcomer = await register_and_login(db_client)
    team_id = await _create(db_client, owner, "Acme", "acme")

    r = await _add(db_client, owner, team_id, newcomer.id, role)

    assert r.status_code == 200
    member = r.json()["member"]
    assert (member["user_id"], member["full_name"], member["role"]) == (
        str(newcomer.id),
        "Al",
        role,
    )
    assert "@example.com" in member["email"]
    listed = await db_client.get(
        "/api/teams.listMembers", params={"team_id": team_id}, headers=owner.headers
    )
    assert [(m["user_id"], m["role"]) for m in listed.json()["members"]] == [
        (str(owner.id), "owner"),
        (str(newcomer.id), role),
    ]


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_add(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    newcomer = await register_and_login(db_client)
    team_id = await _create(db_client, owner, "Acme", "acme")
    await _join(team_id, other, role)

    r = await _add(db_client, other, team_id, newcomer.id)

    assert r.status_code == 403
    assert r.json()["error"] == "permission_denied"
    assert "member" not in r.json()
    listed = await db_client.get(
        "/api/teams.listMembers", params={"team_id": team_id}, headers=owner.headers
    )
    assert [m["user_id"] for m in listed.json()["members"]] == [str(owner.id), str(other.id)]


async def test_non_member_and_unknown_team_are_identical_404s(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    newcomer = await register_and_login(db_client)
    team_id = await _create(db_client, owner, "Acme", "acme")

    foreign = await _add(db_client, outsider, team_id, newcomer.id)
    unknown = await _add(db_client, outsider, str(uuid.uuid4()), newcomer.id)

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert foreign.json()["error"] == "not_found"


async def test_unknown_user_is_a_clear_error_and_adds_nobody(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create(db_client, owner, "Acme", "acme")

    r = await _add(db_client, owner, team_id, uuid.uuid4())

    assert r.status_code == 409
    body = r.json()
    assert body["error"] == "user_not_found"
    assert body["message"] == "No such user in this workspace."
    listed = await db_client.get(
        "/api/teams.listMembers", params={"team_id": team_id}, headers=owner.headers
    )
    assert [m["user_id"] for m in listed.json()["members"]] == [str(owner.id)]


@pytest.mark.parametrize("role", ["owner", "contributor", "viewer"])
async def test_adding_an_existing_member_is_a_clear_error_and_changes_nothing(
    db_client: AsyncClient, role: str
) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    team_id = await _create(db_client, owner, "Acme", "acme")
    await _join(team_id, other, Role.VIEWER)

    r = await _add(db_client, owner, team_id, other.id, role)
    owner_again = await _add(db_client, owner, team_id, owner.id, role)

    assert r.status_code == owner_again.status_code == 409
    assert r.json()["error"] == owner_again.json()["error"] == "already_member"
    assert r.json()["message"] == "That user is already a member."
    listed = await db_client.get(
        "/api/teams.listMembers", params={"team_id": team_id}, headers=owner.headers
    )
    assert [(m["user_id"], m["role"]) for m in listed.json()["members"]] == [
        (str(owner.id), "owner"),
        (str(other.id), "viewer"),
    ]


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post(
        "/api/teams.addMember",
        json={"team_id": str(uuid.uuid4()), "user_id": str(uuid.uuid4()), "role": "contributor"},
    )
    assert r.status_code == 401


async def test_unknown_role_is_422(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create(db_client, owner, "Acme", "acme")
    r = await _add(db_client, owner, team_id, owner.id, "boss")
    assert r.status_code == 422


async def test_adding_is_audited_and_a_rejected_add_is_not(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    newcomer = await register_and_login(db_client)
    team_id = await _create(db_client, owner, "Acme", "acme")

    await _add(db_client, owner, team_id, newcomer.id, "viewer")
    duplicate = await _add(db_client, owner, team_id, newcomer.id, "owner")

    assert duplicate.status_code == 409
    assert await _member_audit(team_id) == [
        (
            "team.member_added",
            str(owner.id),
            {"user_id": str(newcomer.id), "after": {"role": "viewer"}},
        )
    ]
