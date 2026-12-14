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


async def _create(
    c: AsyncClient, user: AuthedUser, team_id: str, name: str = "Public API", key: str = "API"
) -> Response:
    return await c.post(
        "/api/projects.create",
        json={"team_id": team_id, "name": name, "key": key},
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
async def test_contributor_and_owner_create_a_project(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    member = owner
    if role is not Role.OWNER:
        member = await register_and_login(db_client)
        await _join(team_id, member, role)

    r = await _create(db_client, member, team_id)

    assert r.status_code == 200
    project = r.json()["project"]
    assert (project["team_id"], project["key"], project["name"]) == (team_id, "API", "Public API")
    assert uuid.UUID(project["id"])
    assert await _stored() == [(team_id, "API", "Public API")]


async def test_viewer_cannot_create(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    viewer = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _join(team_id, viewer, Role.VIEWER)

    r = await _create(db_client, viewer, team_id)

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
        "/api/projects.create", json={"team_id": str(uuid.uuid4()), "name": "A", "key": "API"}
    )
    assert r.status_code == 401


async def test_blank_name_is_422(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _create(db_client, owner, team_id, name="   ")

    assert r.status_code == 422


@pytest.mark.parametrize("key", ["A", "ABCDEFG", "api", "Api", "AP1", "A-B", "AP I", "", " API"])
async def test_malformed_key_is_rejected_with_the_rule(db_client: AsyncClient, key: str) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _create(db_client, owner, team_id, key=key)

    assert r.status_code == 422
    assert r.json()["details"]["fields"] == [
        {
            "field": "key",
            "message": "A project key must be two to six capital letters, for example API.",
        }
    ]
    assert await _stored() == []


@pytest.mark.parametrize("key", ["AB", "API", "ABCDEF"])
async def test_two_to_six_capital_letters_are_accepted(db_client: AsyncClient, key: str) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _create(db_client, owner, team_id, key=key)

    assert r.status_code == 200
    assert r.json()["project"]["key"] == key


async def test_taken_key_is_a_clear_error_and_changes_nothing(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _create(db_client, owner, team_id, name="Public API", key="API")

    r = await _create(db_client, owner, team_id, name="Other API", key="API")

    assert r.status_code == 409
    assert r.json()["error"] == "key_taken"
    assert r.json()["message"] == "That project key is already taken."
    assert await _stored() == [(team_id, "API", "Public API")]


async def test_same_key_may_be_used_in_another_team(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    first_team = await _create_team(db_client, owner, "acme")
    second_team = await _create_team(db_client, owner, "globex")

    first = await _create(db_client, owner, first_team)
    second = await _create(db_client, owner, second_team)

    assert first.status_code == second.status_code == 200
    assert sorted(await _stored()) == sorted(
        [(first_team, "API", "Public API"), (second_team, "API", "Public API")]
    )


async def test_create_is_audited_and_rejections_leave_no_entry(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    viewer = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _join(team_id, viewer, Role.VIEWER)

    created = await _create(db_client, owner, team_id)
    duplicate = await _create(db_client, owner, team_id)
    refused = await _create(db_client, viewer, team_id, key="WEB")

    assert (created.status_code, duplicate.status_code, refused.status_code) == (200, 409, 403)
    assert await _project_audit(team_id) == [
        (
            "project.created",
            str(owner.id),
            created.json()["project"]["id"],
            {"after": {"key": "API", "name": "Public API"}},
        )
    ]
