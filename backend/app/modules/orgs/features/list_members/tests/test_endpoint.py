import uuid

import pytest
from httpx import AsyncClient, Response

from app.modules.orgs.persistence.repositories import SqlMembershipRepository
from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.factories import make_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_orgs")]


async def _create(c: AsyncClient, user: AuthedUser, name: str, slug: str) -> str:
    r = await c.post("/api/orgs.create", json={"name": name, "slug": slug}, headers=user.headers)
    assert r.status_code == 200
    return str(r.json()["org"]["id"])


async def _join(org_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        membership = make_membership(user.id, uuid.UUID(org_id), role)
        await SqlMembershipRepository(session).add(membership)
        await commit_session(session)


async def _list(c: AsyncClient, user: AuthedUser, org_id: str) -> Response:
    return await c.get("/api/orgs.listMembers", params={"org_id": org_id}, headers=user.headers)


async def test_owner_lists_the_members_of_the_org(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    colleague = await register_and_login(db_client)
    org_id = await _create(db_client, owner, "Acme", "acme")
    await _join(org_id, colleague, Role.VIEWER)

    r = await _list(db_client, owner, org_id)

    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert [(m["user_id"], m["role"]) for m in body["members"]] == [
        (str(owner.id), "owner"),
        (str(colleague.id), "viewer"),
    ]
    assert set(body["members"][0]) == {"user_id", "email", "full_name", "role"}
    assert body["members"][0]["full_name"] == "Al"
    assert "@example.com" in body["members"][0]["email"]


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_list(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    org_id = await _create(db_client, owner, "Acme", "acme")
    await _join(org_id, other, role)

    r = await _list(db_client, other, org_id)

    assert r.status_code == 403
    assert r.json()["error"] == "permission_denied"
    assert "members" not in r.json()


async def test_other_orgs_members_are_not_listed(db_client: AsyncClient) -> None:
    a = await register_and_login(db_client)
    b = await register_and_login(db_client)
    org_a = await _create(db_client, a, "A", "org-a")
    await _create(db_client, b, "B", "org-b")

    r = await _list(db_client, a, org_a)

    assert [m["user_id"] for m in r.json()["members"]] == [str(a.id)]


async def test_non_member_and_unknown_org_are_identical_404s(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    org_id = await _create(db_client, owner, "Acme", "acme")

    foreign = await _list(db_client, outsider, org_id)
    unknown = await _list(db_client, outsider, str(uuid.uuid4()))

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert foreign.json()["error"] == "not_found"


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.get("/api/orgs.listMembers", params={"org_id": str(uuid.uuid4())})
    assert r.status_code == 401
    assert r.json()["error"] == "not_authed"


async def test_post_is_405(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    r = await db_client.post("/api/orgs.listMembers", json={}, headers=user.headers)
    assert r.status_code == 405


async def test_missing_or_malformed_org_id_is_422(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    missing = await db_client.get("/api/orgs.listMembers", headers=user.headers)
    malformed = await _list(db_client, user, "nope")
    assert missing.status_code == malformed.status_code == 422
    assert malformed.json()["error"] == "invalid_arguments"
