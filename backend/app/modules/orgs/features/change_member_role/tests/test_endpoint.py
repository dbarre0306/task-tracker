import uuid

import pytest
from httpx import AsyncClient, Response

from app.modules.orgs.persistence.repositories import SqlMembershipRepository
from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.factories import make_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_orgs")]


async def _create(c: AsyncClient, user: AuthedUser) -> str:
    r = await c.post(
        "/api/orgs.create", json={"name": "Acme", "slug": "acme"}, headers=user.headers
    )
    assert r.status_code == 200
    return str(r.json()["org"]["id"])


async def _join(org_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await SqlMembershipRepository(session).add(
            make_membership(user.id, uuid.UUID(org_id), role)
        )
        await commit_session(session)


async def _change(
    c: AsyncClient, actor: AuthedUser, org_id: str, user_id: uuid.UUID, role: str
) -> Response:
    return await c.post(
        "/api/orgs.changeMemberRole",
        json={"org_id": org_id, "user_id": str(user_id), "role": role},
        headers=actor.headers,
    )


async def _roles(c: AsyncClient, actor: AuthedUser, org_id: str) -> list[tuple[str, str]]:
    r = await c.get("/api/orgs.listMembers", params={"org_id": org_id}, headers=actor.headers)
    return [(m["user_id"], m["role"]) for m in r.json()["members"]]


@pytest.mark.parametrize("old", [Role.OWNER, Role.MEMBER, Role.VIEWER])
@pytest.mark.parametrize("new", ["owner", "member", "viewer"])
async def test_owner_changes_a_members_role(db_client: AsyncClient, old: Role, new: str) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    org_id = await _create(db_client, owner)
    await _join(org_id, other, old)

    r = await _change(db_client, owner, org_id, other.id, new)

    assert r.status_code == 200
    member = r.json()["member"]
    assert (member["user_id"], member["role"]) == (str(other.id), new)
    assert await _roles(db_client, owner, org_id) == [
        (str(owner.id), "owner"),
        (str(other.id), new),
    ]


@pytest.mark.parametrize("new", ["member", "viewer"])
async def test_the_only_owner_cannot_be_demoted(db_client: AsyncClient, new: str) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    org_id = await _create(db_client, owner)
    await _join(org_id, other, Role.MEMBER)

    r = await _change(db_client, owner, org_id, owner.id, new)

    assert r.status_code == 409
    assert r.json()["error"] == "last_owner"
    assert r.json()["message"] == "An organization needs at least one owner."
    assert await _roles(db_client, owner, org_id) == [
        (str(owner.id), "owner"),
        (str(other.id), "member"),
    ]


async def test_an_owner_can_be_demoted_when_another_owner_remains(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    org_id = await _create(db_client, owner)
    await _join(org_id, other, Role.OWNER)

    r = await _change(db_client, other, org_id, owner.id, "member")

    assert r.status_code == 200
    assert await _roles(db_client, other, org_id) == [
        (str(owner.id), "member"),
        (str(other.id), "owner"),
    ]


@pytest.mark.parametrize("role", [Role.MEMBER, Role.VIEWER])
async def test_only_owners_may_change_roles(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    org_id = await _create(db_client, owner)
    await _join(org_id, other, role)

    promote_self = await _change(db_client, other, org_id, other.id, "owner")
    demote_owner = await _change(db_client, other, org_id, owner.id, "viewer")

    for r in (promote_self, demote_owner):
        assert r.status_code == 403
        assert r.json()["error"] == "permission_denied"
        assert "member" not in r.json()
    assert await _roles(db_client, owner, org_id) == [
        (str(owner.id), "owner"),
        (str(other.id), role.value),
    ]


async def test_non_member_and_unknown_org_are_identical_404s(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    org_id = await _create(db_client, owner)

    foreign = await _change(db_client, outsider, org_id, owner.id, "viewer")
    unknown = await _change(db_client, outsider, str(uuid.uuid4()), owner.id, "viewer")

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert foreign.json()["error"] == "not_found"
    assert await _roles(db_client, owner, org_id) == [(str(owner.id), "owner")]


async def test_user_who_is_not_a_member_is_404(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    stranger = await register_and_login(db_client)
    org_id = await _create(db_client, owner)

    r = await _change(db_client, owner, org_id, stranger.id, "member")

    assert r.status_code == 404
    assert r.json()["error"] == "not_found"
    assert await _roles(db_client, owner, org_id) == [(str(owner.id), "owner")]


async def test_unknown_role_is_422(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create(db_client, owner)
    r = await _change(db_client, owner, org_id, owner.id, "boss")
    assert r.status_code == 422


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post(
        "/api/orgs.changeMemberRole",
        json={"org_id": str(uuid.uuid4()), "user_id": str(uuid.uuid4()), "role": "member"},
    )
    assert r.status_code == 401
