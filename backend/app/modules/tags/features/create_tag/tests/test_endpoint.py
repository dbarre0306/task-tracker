import uuid

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_tags")]


async def _create_org(c: AsyncClient, user: AuthedUser, slug: str = "acme") -> str:
    r = await c.post("/api/orgs.create", json={"name": "Acme", "slug": slug}, headers=user.headers)
    assert r.status_code == 200
    return str(r.json()["org"]["id"])


async def _join(org_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(org_id), role)
        await commit_session(session)


async def _create(
    c: AsyncClient, user: AuthedUser, org_id: str, name: str = "Bug", color: str = "red"
) -> Response:
    return await c.post(
        "/api/tags.create",
        json={"org_id": org_id, "name": name, "color": color},
        headers=user.headers,
    )


async def _stored() -> list[tuple[str, str, str]]:
    async with get_sessionmaker()() as session:
        rows = await session.execute(text("SELECT org_id, name, color FROM tags"))
        return [(str(o), n, c) for o, n, c in rows]


async def _tag_audit(org_id: str) -> list[tuple[str, str, str, dict[str, object]]]:
    """The org's tag audit entries as (action, actor_id, entity_id, changes), oldest first."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text(
                "SELECT action, actor_id, entity_id, changes FROM audit_log"
                " WHERE org_id = :o AND entity_type = 'tag' ORDER BY created_at, id"
            ),
            {"o": org_id},
        )
        return [(a, str(actor), str(e), changes) for a, actor, e, changes in rows]


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.OWNER])
async def test_contributor_and_owner_create_a_tag(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    member = owner
    if role is not Role.OWNER:
        member = await register_and_login(db_client)
        await _join(org_id, member, role)

    r = await _create(db_client, member, org_id, name="  Bug  ", color="blue")

    assert r.status_code == 200
    tag = r.json()["tag"]
    assert (tag["org_id"], tag["name"], tag["color"]) == (org_id, "Bug", "blue")
    assert tag["is_active"] is True
    assert uuid.UUID(tag["id"])
    assert await _stored() == [(org_id, "Bug", "blue")]


async def test_viewer_cannot_create(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    viewer = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    await _join(org_id, viewer, Role.VIEWER)

    r = await _create(db_client, viewer, org_id)

    assert r.status_code == 403
    assert r.json()["error"] == "permission_denied"
    assert await _stored() == []


async def test_non_member_gets_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)

    foreign = await _create(db_client, outsider, org_id)
    unknown = await _create(db_client, outsider, str(uuid.uuid4()))

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert await _stored() == []


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post(
        "/api/tags.create", json={"org_id": str(uuid.uuid4()), "name": "Bug", "color": "red"}
    )
    assert r.status_code == 401


@pytest.mark.parametrize("name", ["", "   ", "x" * 31])
async def test_blank_or_long_name_is_422(db_client: AsyncClient, name: str) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)

    r = await _create(db_client, owner, org_id, name=name)

    assert r.status_code == 422
    assert await _stored() == []


@pytest.mark.parametrize("color", ["Red", "#ff0000", "magenta", ""])
async def test_color_outside_the_palette_is_422(db_client: AsyncClient, color: str) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)

    r = await _create(db_client, owner, org_id, color=color)

    assert r.status_code == 422
    assert await _stored() == []


async def test_taken_name_in_any_case_is_a_clear_error(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    await _create(db_client, owner, org_id, name="Bug")

    r = await _create(db_client, owner, org_id, name="bUG", color="green")

    assert r.status_code == 409
    assert r.json()["error"] == "tag_name_taken"
    assert r.json()["message"] == "That tag name is already taken."
    assert await _stored() == [(org_id, "Bug", "red")]


async def test_same_name_may_be_used_in_another_org(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    first_org = await _create_org(db_client, owner, "acme")
    second_org = await _create_org(db_client, owner, "globex")

    first = await _create(db_client, owner, first_org)
    second = await _create(db_client, owner, second_org)

    assert first.status_code == second.status_code == 200
    assert sorted(await _stored()) == sorted(
        [(first_org, "Bug", "red"), (second_org, "Bug", "red")]
    )


async def test_create_is_audited_and_rejections_leave_no_entry(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    viewer = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    await _join(org_id, viewer, Role.VIEWER)

    created = await _create(db_client, owner, org_id)
    duplicate = await _create(db_client, owner, org_id)
    refused = await _create(db_client, viewer, org_id, name="Chore")

    assert (created.status_code, duplicate.status_code, refused.status_code) == (200, 409, 403)
    assert await _tag_audit(org_id) == [
        (
            "tag.created",
            str(owner.id),
            created.json()["tag"]["id"],
            {"after": {"name": "Bug", "color": "red", "is_active": True}},
        )
    ]


async def test_a_new_tag_is_stored_active(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)

    r = await _create(db_client, owner, org_id)

    async with get_sessionmaker()() as session:
        active = await session.scalar(
            text("SELECT is_active FROM tags WHERE id = :id"), {"id": r.json()["tag"]["id"]}
        )
    assert active is True
