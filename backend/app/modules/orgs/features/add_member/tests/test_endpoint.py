import uuid

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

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


async def _email_of(c: AsyncClient, user: AuthedUser) -> str:
    r = await c.get("/api/users.me", headers=user.headers)
    return str(r.json()["user"]["email"])


async def _add(
    c: AsyncClient, actor: AuthedUser, org_id: str, email: str, role: str = "contributor"
) -> Response:
    return await c.post(
        "/api/orgs.addMember",
        json={"org_id": org_id, "email": email, "role": role},
        headers=actor.headers,
    )


async def _join(org_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await SqlMembershipRepository(session).add(
            make_membership(user.id, uuid.UUID(org_id), role)
        )
        await commit_session(session)


async def _member_audit(org_id: str) -> list[tuple[str, str, dict[str, object]]]:
    """The org's membership audit entries as (action, actor_id, changes), oldest first."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text(
                "SELECT action, actor_id, changes FROM audit_log"
                " WHERE org_id = :o AND action LIKE 'org.member_%' ORDER BY created_at, id"
            ),
            {"o": org_id},
        )
        return [(a, str(actor), changes) for a, actor, changes in rows]


@pytest.mark.parametrize("role", ["owner", "contributor", "viewer"])
async def test_owner_adds_an_existing_user_with_the_chosen_role(
    db_client: AsyncClient, role: str
) -> None:
    owner = await register_and_login(db_client)
    newcomer = await register_and_login(db_client)
    org_id = await _create(db_client, owner, "Acme", "acme")
    email = await _email_of(db_client, newcomer)

    r = await _add(db_client, owner, org_id, email, role)

    assert r.status_code == 200
    member = r.json()["member"]
    assert (member["user_id"], member["email"], member["role"]) == (
        str(newcomer.id),
        email,
        role,
    )
    listed = await db_client.get(
        "/api/orgs.listMembers", params={"org_id": org_id}, headers=owner.headers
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
    org_id = await _create(db_client, owner, "Acme", "acme")
    await _join(org_id, other, role)

    r = await _add(db_client, other, org_id, await _email_of(db_client, newcomer))

    assert r.status_code == 403
    assert r.json()["error"] == "permission_denied"
    assert "member" not in r.json()
    listed = await db_client.get(
        "/api/orgs.listMembers", params={"org_id": org_id}, headers=owner.headers
    )
    assert [m["user_id"] for m in listed.json()["members"]] == [str(owner.id), str(other.id)]


async def test_non_member_and_unknown_org_are_identical_404s(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    newcomer = await register_and_login(db_client)
    org_id = await _create(db_client, owner, "Acme", "acme")
    email = await _email_of(db_client, newcomer)

    foreign = await _add(db_client, outsider, org_id, email)
    unknown = await _add(db_client, outsider, str(uuid.uuid4()), email)

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert foreign.json()["error"] == "not_found"


async def test_unknown_email_is_a_clear_error_and_adds_nobody(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create(db_client, owner, "Acme", "acme")

    r = await _add(db_client, owner, org_id, "nobody@example.com")

    assert r.status_code == 409
    body = r.json()
    assert body["error"] == "user_not_found"
    assert body["message"] == "No user has that email address."
    listed = await db_client.get(
        "/api/orgs.listMembers", params={"org_id": org_id}, headers=owner.headers
    )
    assert [m["user_id"] for m in listed.json()["members"]] == [str(owner.id)]


@pytest.mark.parametrize("role", ["owner", "contributor", "viewer"])
async def test_adding_an_existing_member_is_a_clear_error_and_changes_nothing(
    db_client: AsyncClient, role: str
) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    org_id = await _create(db_client, owner, "Acme", "acme")
    await _join(org_id, other, Role.VIEWER)

    r = await _add(db_client, owner, org_id, await _email_of(db_client, other), role)
    owner_again = await _add(db_client, owner, org_id, await _email_of(db_client, owner), role)

    assert r.status_code == owner_again.status_code == 409
    assert r.json()["error"] == owner_again.json()["error"] == "already_member"
    assert r.json()["message"] == "That user is already a member."
    listed = await db_client.get(
        "/api/orgs.listMembers", params={"org_id": org_id}, headers=owner.headers
    )
    assert [(m["user_id"], m["role"]) for m in listed.json()["members"]] == [
        (str(owner.id), "owner"),
        (str(other.id), "viewer"),
    ]


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post(
        "/api/orgs.addMember",
        json={"org_id": str(uuid.uuid4()), "email": "a@example.com", "role": "contributor"},
    )
    assert r.status_code == 401


async def test_unknown_role_is_422(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create(db_client, owner, "Acme", "acme")
    r = await _add(db_client, owner, org_id, "a@example.com", "boss")
    assert r.status_code == 422


async def test_adding_is_audited_and_a_rejected_add_is_not(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    newcomer = await register_and_login(db_client)
    org_id = await _create(db_client, owner, "Acme", "acme")
    email = await _email_of(db_client, newcomer)

    await _add(db_client, owner, org_id, email, "viewer")
    duplicate = await _add(db_client, owner, org_id, email, "owner")

    assert duplicate.status_code == 409
    assert await _member_audit(org_id) == [
        (
            "org.member_added",
            str(owner.id),
            {"user_id": str(newcomer.id), "after": {"role": "viewer"}},
        )
    ]
