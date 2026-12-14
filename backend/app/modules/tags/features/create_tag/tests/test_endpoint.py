import asyncio
import uuid

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from app.modules.tags.domain.tag import MAX_TAGS_PER_TEAM
from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership, insert_tag
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_tags")]


async def _create_team(c: AsyncClient, user: AuthedUser, slug: str = "acme") -> str:
    r = await c.post("/api/teams.create", json={"name": "Acme", "slug": slug}, headers=user.headers)
    assert r.status_code == 200
    return str(r.json()["team"]["id"])


async def _join(team_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(team_id), role)
        await commit_session(session)


async def _create(
    c: AsyncClient, user: AuthedUser, team_id: str, name: str = "Bug", color: str = "red"
) -> Response:
    return await c.post(
        "/api/tags.create",
        json={"team_id": team_id, "name": name, "color": color},
        headers=user.headers,
    )


async def _stored() -> list[tuple[str, str, str]]:
    async with get_sessionmaker()() as session:
        rows = await session.execute(text("SELECT team_id, name, color FROM tags"))
        return [(str(o), n, c) for o, n, c in rows]


async def _tag_audit(team_id: str) -> list[tuple[str, str, str, dict[str, object]]]:
    """The team's tag audit entries as (action, actor_id, entity_id, changes), oldest first."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text(
                "SELECT action, actor_id, entity_id, changes FROM audit_log"
                " WHERE team_id = :o AND entity_type = 'tag' ORDER BY created_at, id"
            ),
            {"o": team_id},
        )
        return [(a, str(actor), str(e), changes) for a, actor, e, changes in rows]


async def test_owner_creates_a_tag(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _create(db_client, owner, team_id, name="  Bug  ", color="blue")

    assert r.status_code == 200
    tag = r.json()["tag"]
    assert (tag["team_id"], tag["name"], tag["color"]) == (team_id, "Bug", "blue")
    assert tag["is_active"] is True
    assert uuid.UUID(tag["id"])
    assert await _stored() == [(team_id, "Bug", "blue")]


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_create(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    member = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _join(team_id, member, role)

    r = await _create(db_client, member, team_id)

    assert r.status_code == 403
    assert r.json()["error"] == "permission_denied"
    assert await _stored() == []


async def test_non_member_gets_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    foreign = await _create(db_client, outsider, team_id)
    unknown = await _create(db_client, outsider, str(uuid.uuid4()))

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert await _stored() == []


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post(
        "/api/tags.create", json={"team_id": str(uuid.uuid4()), "name": "Bug", "color": "red"}
    )
    assert r.status_code == 401


@pytest.mark.parametrize("name", ["", "   ", "x" * 31])
async def test_blank_or_long_name_is_422(db_client: AsyncClient, name: str) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _create(db_client, owner, team_id, name=name)

    assert r.status_code == 422
    assert await _stored() == []


@pytest.mark.parametrize("color", ["Red", "#ff0000", "magenta", ""])
async def test_color_outside_the_palette_is_422(db_client: AsyncClient, color: str) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _create(db_client, owner, team_id, color=color)

    assert r.status_code == 422
    assert await _stored() == []


async def test_taken_name_in_any_case_is_a_clear_error(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _create(db_client, owner, team_id, name="Bug")

    r = await _create(db_client, owner, team_id, name="bUG", color="green")

    assert r.status_code == 409
    assert r.json()["error"] == "tag_name_taken"
    assert r.json()["message"] == "That tag name is already taken."
    assert await _stored() == [(team_id, "Bug", "red")]


async def test_same_name_may_be_used_in_another_team(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    first_team = await _create_team(db_client, owner, "acme")
    second_team = await _create_team(db_client, owner, "globex")

    first = await _create(db_client, owner, first_team)
    second = await _create(db_client, owner, second_team)

    assert first.status_code == second.status_code == 200
    assert sorted(await _stored()) == sorted(
        [(first_team, "Bug", "red"), (second_team, "Bug", "red")]
    )


async def test_create_is_audited_and_rejections_leave_no_entry(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    viewer = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _join(team_id, viewer, Role.VIEWER)

    created = await _create(db_client, owner, team_id)
    duplicate = await _create(db_client, owner, team_id)
    refused = await _create(db_client, viewer, team_id, name="Chore")

    assert (created.status_code, duplicate.status_code, refused.status_code) == (200, 409, 403)
    assert await _tag_audit(team_id) == [
        (
            "tag.created",
            str(owner.id),
            created.json()["tag"]["id"],
            {"after": {"name": "Bug", "color": "red", "is_active": True}},
        )
    ]


async def test_a_new_tag_is_stored_active(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _create(db_client, owner, team_id)

    async with get_sessionmaker()() as session:
        active = await session.scalar(
            text("SELECT is_active FROM tags WHERE id = :id"), {"id": r.json()["tag"]["id"]}
        )
    assert active is True


async def _fill(team_id: str, count: int, *, inactive: int = 0) -> None:
    """Give the team `count` tags, the first `inactive` of them inactive."""
    async with get_sessionmaker()() as session:
        for n in range(count):
            await insert_tag(session, uuid.UUID(team_id), f"Tag {n}", is_active=n >= inactive)
        await commit_session(session)


async def test_the_team_can_have_up_to_the_limit_of_tags(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _fill(team_id, MAX_TAGS_PER_TEAM - 1)

    last = await _create(db_client, owner, team_id, name="Last")
    over = await _create(db_client, owner, team_id, name="Over")

    assert last.status_code == 200
    assert over.status_code == 409
    assert over.json()["error"] == "tag_limit_reached"
    assert over.json()["details"] == {"limit": MAX_TAGS_PER_TEAM}
    assert len(await _stored()) == MAX_TAGS_PER_TEAM


async def test_inactive_tags_count_toward_the_limit(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _fill(team_id, MAX_TAGS_PER_TEAM, inactive=MAX_TAGS_PER_TEAM)

    r = await _create(db_client, owner, team_id, name="New")

    assert r.status_code == 409
    assert r.json()["error"] == "tag_limit_reached"


async def test_the_limit_is_per_team(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    full_team = await _create_team(db_client, owner, "acme")
    other_team = await _create_team(db_client, owner, "globex")
    await _fill(full_team, MAX_TAGS_PER_TEAM)

    r = await _create(db_client, owner, other_team)

    assert r.status_code == 200


async def test_two_creates_for_the_last_place_get_one_tag(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _fill(team_id, MAX_TAGS_PER_TEAM - 1)

    first, second = await asyncio.gather(
        _create(db_client, owner, team_id, name="One"),
        _create(db_client, owner, team_id, name="Two"),
    )

    assert sorted([first.status_code, second.status_code]) == [200, 409]
    assert len(await _stored()) == MAX_TAGS_PER_TEAM
