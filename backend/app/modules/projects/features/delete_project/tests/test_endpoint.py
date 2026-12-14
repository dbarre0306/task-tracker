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


async def _create(c: AsyncClient, user: AuthedUser, team_id: str, key: str = "API") -> None:
    r = await c.post(
        "/api/projects.create",
        json={"team_id": team_id, "name": "Public API", "key": key},
        headers=user.headers,
    )
    assert r.status_code == 200


async def _delete(c: AsyncClient, user: AuthedUser, team_id: str, key: str = "API") -> Response:
    return await c.post(
        "/api/projects.delete", json={"team_id": team_id, "key": key}, headers=user.headers
    )


async def _rows() -> list[tuple[str, bool]]:
    """Every stored project (deleted ones included) as (key, is_deleted)."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text("SELECT key, deleted_at IS NOT NULL FROM projects ORDER BY key")
        )
        return [(k, d) for k, d in rows]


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


async def test_owner_deletes_a_project_and_the_row_is_kept(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _create(db_client, owner, team_id, "API")
    await _create(db_client, owner, team_id, "WEB")

    r = await _delete(db_client, owner, team_id)

    assert r.status_code == 200
    assert r.json() == {"ok": True}
    assert await _rows() == [("API", True), ("WEB", False)]


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_delete(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    member = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _create(db_client, owner, team_id)
    await _join(team_id, member, role)

    r = await _delete(db_client, member, team_id)

    assert r.status_code == 403
    assert r.json()["error"] == "permission_denied"
    assert await _rows() == [("API", False)]


async def test_non_member_gets_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _create(db_client, owner, team_id)

    foreign = await _delete(db_client, outsider, team_id)
    unknown = await _delete(db_client, outsider, str(uuid.uuid4()))

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert await _rows() == [("API", False)]


async def test_unknown_key_is_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _delete(db_client, owner, team_id, key="NOPE")

    assert r.status_code == 404
    assert r.json()["error"] == "not_found"


async def test_key_of_another_team_is_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    first_team = await _create_team(db_client, owner, "acme")
    second_team = await _create_team(db_client, owner, "globex")
    await _create(db_client, owner, first_team)

    r = await _delete(db_client, owner, second_team)

    assert r.status_code == 404
    assert await _rows() == [("API", False)]


async def test_deleting_twice_is_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _create(db_client, owner, team_id)
    assert (await _delete(db_client, owner, team_id)).status_code == 200

    again = await _delete(db_client, owner, team_id)

    assert again.status_code == 404
    assert await _rows() == [("API", True)]


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post(
        "/api/projects.delete", json={"team_id": str(uuid.uuid4()), "key": "API"}
    )
    assert r.status_code == 401


async def test_delete_is_audited_and_refusals_leave_no_entry(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    contributor = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _create(db_client, owner, team_id)
    await _join(team_id, contributor, Role.CONTRIBUTOR)

    refused = await _delete(db_client, contributor, team_id)
    deleted = await _delete(db_client, owner, team_id)
    again = await _delete(db_client, owner, team_id)

    assert (refused.status_code, deleted.status_code, again.status_code) == (403, 200, 404)
    audit = await _project_audit(team_id)
    assert [(a, actor) for a, actor, _, _ in audit] == [
        ("project.created", str(owner.id)),
        ("project.deleted", str(owner.id)),
    ]
    assert audit[-1][3] == {"before": {"key": "API", "name": "Public API"}}
