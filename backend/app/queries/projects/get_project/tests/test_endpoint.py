import uuid

import pytest
from httpx import AsyncClient, Response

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


async def _create(c: AsyncClient, user: AuthedUser, team_id: str, key: str) -> str:
    r = await c.post(
        "/api/projects.create",
        json={"team_id": team_id, "name": f"Project {key}", "key": key},
        headers=user.headers,
    )
    assert r.status_code == 200
    return str(r.json()["project"]["id"])


async def _get(c: AsyncClient, user: AuthedUser, team_id: str, key: str) -> Response:
    return await c.get(
        "/api/projects.get", params={"team_id": team_id, "key": key}, headers=user.headers
    )


@pytest.mark.parametrize("role", [Role.OWNER, Role.CONTRIBUTOR, Role.VIEWER])
async def test_every_member_opens_a_project_by_key(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    project_id = await _create(db_client, owner, team_id, "API")
    await _create(db_client, owner, team_id, "WEB")
    member = owner
    if role is not Role.OWNER:
        member = await register_and_login(db_client)
        await _join(team_id, member, role)

    r = await _get(db_client, member, team_id, "API")

    assert r.status_code == 200
    assert r.json() == {
        "ok": True,
        "project": {"id": project_id, "team_id": team_id, "key": "API", "name": "Project API"},
    }


async def test_unknown_key_is_404(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _get(db_client, owner, team_id, "NOPE")

    assert r.status_code == 404
    assert r.json()["error"] == "not_found"


async def test_project_of_another_team_is_404(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    first_team = await _create_team(db_client, owner, "acme")
    second_team = await _create_team(db_client, owner, "globex")
    await _create(db_client, owner, second_team, "API")

    r = await _get(db_client, owner, first_team, "API")

    assert r.status_code == 404


async def test_non_member_and_unknown_team_are_identical_404s(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _create(db_client, owner, team_id, "API")

    foreign = await _get(db_client, outsider, team_id, "API")
    unknown = await _get(db_client, outsider, str(uuid.uuid4()), "API")

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert "project" not in foreign.json()


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.get(
        "/api/projects.get", params={"team_id": str(uuid.uuid4()), "key": "API"}
    )
    assert r.status_code == 401


async def test_post_is_405(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    r = await db_client.post("/api/projects.get", json={}, headers=user.headers)
    assert r.status_code == 405


@pytest.mark.parametrize("params", [{}, {"team_id": "nope", "key": "API"}, {"key": ""}])
async def test_missing_or_malformed_arguments_are_422(
    db_client: AsyncClient, params: dict[str, str]
) -> None:
    user = await register_and_login(db_client)
    r = await db_client.get("/api/projects.get", params=params, headers=user.headers)
    assert r.status_code == 422


async def test_deleted_project_is_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _create(db_client, owner, team_id, "API")
    deleted = await db_client.post(
        "/api/projects.delete", json={"team_id": team_id, "key": "API"}, headers=owner.headers
    )
    assert deleted.status_code == 200

    r = await _get(db_client, owner, team_id, "API")

    assert r.status_code == 404
    assert r.json()["error"] == "not_found"
