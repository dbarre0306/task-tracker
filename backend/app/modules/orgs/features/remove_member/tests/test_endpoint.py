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


async def _remove(c: AsyncClient, actor: AuthedUser, org_id: str, user_id: uuid.UUID) -> Response:
    return await c.post(
        "/api/orgs.removeMember",
        json={"org_id": org_id, "user_id": str(user_id)},
        headers=actor.headers,
    )


async def _member_ids(c: AsyncClient, actor: AuthedUser, org_id: str) -> list[str]:
    r = await c.get("/api/orgs.listMembers", params={"org_id": org_id}, headers=actor.headers)
    return [m["user_id"] for m in r.json()["members"]]


async def test_owner_removes_a_member_who_then_loses_access(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    org_id = await _create(db_client, owner)
    await _join(org_id, other, Role.CONTRIBUTOR)

    r = await _remove(db_client, owner, org_id, other.id)

    assert r.status_code == 200
    assert r.json() == {"ok": True}
    assert await _member_ids(db_client, owner, org_id) == [str(owner.id)]
    after = await db_client.get("/api/orgs.info", params={"org_id": org_id}, headers=other.headers)
    assert after.status_code == 404


async def test_user_who_is_not_a_member_is_404(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    stranger = await register_and_login(db_client)
    org_id = await _create(db_client, owner)

    r = await _remove(db_client, owner, org_id, stranger.id)

    assert r.status_code == 404
    assert r.json()["error"] == "not_found"
    assert await _member_ids(db_client, owner, org_id) == [str(owner.id)]


async def test_the_only_owner_cannot_be_removed(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    org_id = await _create(db_client, owner)
    await _join(org_id, other, Role.CONTRIBUTOR)

    r = await _remove(db_client, owner, org_id, owner.id)

    assert r.status_code == 409
    assert r.json()["error"] == "last_owner"
    assert r.json()["message"] == "An organization needs at least one owner."
    assert await _member_ids(db_client, owner, org_id) == [str(owner.id), str(other.id)]


async def test_an_owner_can_be_removed_when_another_owner_remains(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    org_id = await _create(db_client, owner)
    await _join(org_id, other, Role.OWNER)

    r = await _remove(db_client, other, org_id, owner.id)

    assert r.status_code == 200
    assert await _member_ids(db_client, other, org_id) == [str(other.id)]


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


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_remove_members(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    org_id = await _create(db_client, owner)
    await _join(org_id, other, role)

    remove_self = await _remove(db_client, other, org_id, other.id)
    remove_owner = await _remove(db_client, other, org_id, owner.id)

    for r in (remove_self, remove_owner):
        assert r.status_code == 403
        assert r.json()["error"] == "permission_denied"
    assert await _member_ids(db_client, owner, org_id) == [str(owner.id), str(other.id)]


async def test_non_member_and_unknown_org_are_identical_404s(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    org_id = await _create(db_client, owner)

    foreign = await _remove(db_client, outsider, org_id, owner.id)
    unknown = await _remove(db_client, outsider, str(uuid.uuid4()), owner.id)

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert foreign.json()["error"] == "not_found"
    assert await _member_ids(db_client, owner, org_id) == [str(owner.id)]


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post(
        "/api/orgs.removeMember",
        json={"org_id": str(uuid.uuid4()), "user_id": str(uuid.uuid4())},
    )
    assert r.status_code == 401


async def test_removal_is_audited_and_a_refused_removal_is_not(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    org_id = await _create(db_client, owner)
    await _join(org_id, other, Role.VIEWER)

    await _remove(db_client, owner, org_id, other.id)
    refused = await _remove(db_client, owner, org_id, owner.id)

    assert refused.status_code == 409
    assert await _member_audit(org_id) == [
        (
            "org.member_removed",
            str(owner.id),
            {"user_id": str(other.id), "before": {"role": "viewer"}},
        )
    ]
