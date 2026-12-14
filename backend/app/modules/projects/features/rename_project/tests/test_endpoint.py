import uuid

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_projects")]


async def _create_team(c: AsyncClient, user: AuthedUser, slug: str = "acme") -> str:
    r = await c.post("/api/teams.create", json={"name": "Acme", "slug": slug}, headers=user.headers)
    assert r.status_code == 200
    return str(r.json()["team"]["id"])


async def _join(team_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(team_id), role)
        await commit_session(session)


async def _create(c: AsyncClient, user: AuthedUser, team_id: str, key: str = "API") -> str:
    r = await c.post(
        "/api/projects.create",
        json={"team_id": team_id, "name": "Public API", "key": key},
        headers=user.headers,
    )
    assert r.status_code == 200
    return str(r.json()["project"]["id"])


async def _rename(
    c: AsyncClient, user: AuthedUser, team_id: str, key: str = "API", name: str = "Partner API"
) -> Response:
    return await c.post(
        "/api/projects.rename",
        json={"team_id": team_id, "key": key, "name": name},
        headers=user.headers,
    )


async def _stored() -> list[tuple[str, str, str]]:
    async with get_sessionmaker()() as session:
        rows = await session.execute(text("SELECT team_id, key, name FROM projects"))
        return [(str(o), k, n) for o, k, n in rows]


async def _project_audit(team_id: str) -> list[tuple[str, str, str, dict[str, object]]]:
    """The team's project audit entries as (action, actor_id, entity_id, changes), oldest first."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text(
                "SELECT action, actor_id, entity_id, changes FROM audit_log"
                " WHERE team_id = :o AND entity_type = 'project' ORDER BY created_at, id"
            ),
            {"o": team_id},
        )
        return [(a, str(actor), str(e), changes) for a, actor, e, changes in rows]


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.OWNER])
async def test_contributor_and_owner_rename_a_project(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    project_id = await _create(db_client, owner, team_id)
    member = owner
    if role is not Role.OWNER:
        member = await register_and_login(db_client)
        await _join(team_id, member, role)

    r = await _rename(db_client, member, team_id)

    assert r.status_code == 200
    assert r.json() == {
        "ok": True,
        "project": {"id": project_id, "team_id": team_id, "key": "API", "name": "Partner API"},
    }
    assert await _stored() == [(team_id, "API", "Partner API")]


async def test_viewer_cannot_rename(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    viewer = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _create(db_client, owner, team_id)
    await _join(team_id, viewer, Role.VIEWER)

    r = await _rename(db_client, viewer, team_id)

    assert r.status_code == 403
    assert r.json()["error"] == "permission_denied"
    assert await _stored() == [(team_id, "API", "Public API")]


async def test_non_member_gets_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _create(db_client, owner, team_id)

    foreign = await _rename(db_client, outsider, team_id)
    unknown = await _rename(db_client, outsider, str(uuid.uuid4()))

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert await _stored() == [(team_id, "API", "Public API")]


async def test_unknown_key_is_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _rename(db_client, owner, team_id, key="NOPE")

    assert r.status_code == 404
    assert r.json()["error"] == "not_found"


async def test_key_of_another_team_is_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    first_team = await _create_team(db_client, owner, "acme")
    second_team = await _create_team(db_client, owner, "globex")
    await _create(db_client, owner, first_team)

    r = await _rename(db_client, owner, second_team)

    assert r.status_code == 404
    assert await _stored() == [(first_team, "API", "Public API")]


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post(
        "/api/projects.rename", json={"team_id": str(uuid.uuid4()), "key": "API", "name": "A"}
    )
    assert r.status_code == 401


@pytest.mark.parametrize("name", ["", "   ", "x" * 81])
async def test_invalid_name_is_422(db_client: AsyncClient, name: str) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _create(db_client, owner, team_id)

    r = await _rename(db_client, owner, team_id, name=name)

    assert r.status_code == 422
    assert await _stored() == [(team_id, "API", "Public API")]


async def test_name_is_trimmed(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _create(db_client, owner, team_id)

    r = await _rename(db_client, owner, team_id, name="  Partner API ")

    assert r.json()["project"]["name"] == "Partner API"
    assert await _stored() == [(team_id, "API", "Partner API")]


async def test_key_cannot_be_changed(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _create(db_client, owner, team_id)

    r = await db_client.post(
        "/api/projects.rename",
        json={"team_id": team_id, "key": "API", "name": "New", "new_key": "WEB"},
        headers=owner.headers,
    )

    assert r.status_code == 422
    assert await _stored() == [(team_id, "API", "Public API")]


async def test_rename_is_audited_with_old_and_new_name(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    viewer = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    project_id = await _create(db_client, owner, team_id)
    await _join(team_id, viewer, Role.VIEWER)

    await _rename(db_client, owner, team_id)
    await _rename(db_client, owner, team_id)  # same name again, no change, no entry
    refused = await _rename(db_client, viewer, team_id, name="Hijacked")

    assert refused.status_code == 403
    audit = await _project_audit(team_id)
    assert [(a, actor, e) for a, actor, e, _ in audit if a == "project.renamed"] == [
        ("project.renamed", str(owner.id), project_id)
    ]
    assert audit[-1][3] == {
        "key": "API",
        "before": {"name": "Public API"},
        "after": {"name": "Partner API"},
    }
