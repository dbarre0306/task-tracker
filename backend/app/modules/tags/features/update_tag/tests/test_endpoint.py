import uuid
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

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


async def _tag(team_id: str, name: str = "Bug") -> str:
    async with get_sessionmaker()() as session:
        tag = await insert_tag(session, uuid.UUID(team_id), name)
        await commit_session(session)
        return str(tag.id)


async def _update(c: AsyncClient, user: AuthedUser, tag_id: str, **fields: Any) -> Response:
    return await c.post("/api/tags.update", json={"tag_id": tag_id, **fields}, headers=user.headers)


async def _stored(tag_id: str) -> tuple[str, str, bool]:
    async with get_sessionmaker()() as session:
        row = (
            await session.execute(
                text("SELECT name, color, is_active FROM tags WHERE id = :id"), {"id": tag_id}
            )
        ).one()
        return row.name, row.color, row.is_active


async def _audit(team_id: str) -> list[tuple[str, dict[str, object]]]:
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text(
                "SELECT action, changes FROM audit_log"
                " WHERE team_id = :o AND entity_type = 'tag' ORDER BY created_at, id"
            ),
            {"o": team_id},
        )
        return [(a, c) for a, c in rows]


async def test_owner_changes_name_color_and_state(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    tag_id = await _tag(team_id)

    r = await _update(db_client, owner, tag_id, name=" Defect ", color="blue", is_active=False)

    assert r.status_code == 200
    assert r.json()["tag"] == {
        "id": tag_id,
        "team_id": team_id,
        "name": "Defect",
        "color": "blue",
        "is_active": False,
    }
    assert await _stored(tag_id) == ("Defect", "blue", False)
    assert await _audit(team_id) == [
        (
            "tag.updated",
            {
                "before": {"name": "Bug", "color": "red", "is_active": True},
                "after": {"name": "Defect", "color": "blue", "is_active": False},
            },
        )
    ]


async def test_only_the_fields_sent_change(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    tag_id = await _tag(team_id)

    r = await _update(db_client, owner, tag_id, is_active=False)

    assert r.status_code == 200
    assert await _stored(tag_id) == ("Bug", "red", False)


async def test_a_tag_can_be_turned_back_on(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    tag_id = await _tag(team_id)
    await _update(db_client, owner, tag_id, is_active=False)

    r = await _update(db_client, owner, tag_id, is_active=True)

    assert r.json()["tag"]["is_active"] is True


async def test_changing_only_the_case_of_its_own_name_is_allowed(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    tag_id = await _tag(team_id, "bug")

    r = await _update(db_client, owner, tag_id, name="Bug")

    assert r.status_code == 200
    assert await _stored(tag_id) == ("Bug", "red", True)


async def test_another_tags_name_in_any_case_is_taken(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _tag(team_id, "Bug")
    tag_id = await _tag(team_id, "Chore")

    r = await _update(db_client, owner, tag_id, name="BUG")

    assert r.status_code == 409
    assert r.json()["error"] == "tag_name_taken"
    assert await _stored(tag_id) == ("Chore", "red", True)
    assert await _audit(team_id) == []


async def test_an_edit_that_changes_nothing_is_not_audited(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    tag_id = await _tag(team_id)

    r = await _update(db_client, owner, tag_id, name="Bug", color="red")

    assert r.status_code == 200
    assert await _audit(team_id) == []


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_update(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    member = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _join(team_id, member, role)
    tag_id = await _tag(team_id)

    r = await _update(db_client, member, tag_id, name="Defect")

    assert r.status_code == 403
    assert r.json()["error"] == "permission_denied"
    assert await _stored(tag_id) == ("Bug", "red", True)


async def test_a_foreign_tag_looks_the_same_as_a_missing_one(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    tag_id = await _tag(team_id)

    foreign = await _update(db_client, outsider, tag_id, name="X")
    unknown = await _update(db_client, outsider, str(uuid.uuid4()), name="X")

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert await _stored(tag_id) == ("Bug", "red", True)


@pytest.mark.parametrize(
    "fields",
    [
        {},
        {"name": None},
        {"color": None},
        {"is_active": None},
        {"name": "   "},
        {"name": "x" * 31},
        {"color": "magenta"},
        {"version": 1},
    ],
)
async def test_bad_edits_are_422(db_client: AsyncClient, fields: dict[str, Any]) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    tag_id = await _tag(team_id)

    r = await _update(db_client, owner, tag_id, **fields)

    assert r.status_code == 422
    assert await _stored(tag_id) == ("Bug", "red", True)


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post("/api/tags.update", json={"tag_id": str(uuid.uuid4()), "name": "X"})
    assert r.status_code == 401
