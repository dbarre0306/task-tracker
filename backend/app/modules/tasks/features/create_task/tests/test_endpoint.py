import uuid

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_tasks")]


async def _create_org(c: AsyncClient, user: AuthedUser, slug: str = "acme") -> str:
    r = await c.post("/api/orgs.create", json={"name": "Acme", "slug": slug}, headers=user.headers)
    assert r.status_code == 200
    return str(r.json()["org"]["id"])


async def _create_project(c: AsyncClient, user: AuthedUser, org_id: str, key: str = "API") -> str:
    """Create the project and return its id."""
    r = await c.post(
        "/api/projects.create",
        json={"org_id": org_id, "name": "Public API", "key": key},
        headers=user.headers,
    )
    assert r.status_code == 200
    return str(r.json()["project"]["id"])


async def _join(org_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(org_id), role)
        await commit_session(session)


async def _create(
    c: AsyncClient,
    user: AuthedUser,
    project_id: str,
    title: str = "Fix login",
) -> Response:
    return await c.post(
        "/api/tasks.create",
        json={"project_id": project_id, "title": title},
        headers=user.headers,
    )


async def _stored() -> list[tuple[str, int, str, str, str, str]]:
    """Every task as (project_id, number, title, status, priority, reporter_id)."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text("SELECT project_id, number, title, status, priority, reporter_id FROM tasks")
        )
        return [(str(p), n, t, s, pr, str(r)) for p, n, t, s, pr, r in rows]


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.OWNER])
async def test_contributor_and_owner_create_a_task(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    project_id = await _create_project(db_client, owner, org_id)
    member = owner
    if role is not Role.OWNER:
        member = await register_and_login(db_client)
        await _join(org_id, member, role)

    r = await _create(db_client, member, project_id)

    assert r.status_code == 200
    task = r.json()["task"]
    assert uuid.UUID(task["id"])
    assert (task["project_id"], task["title"]) == (project_id, "Fix login")
    assert (task["status"], task["priority"]) == ("todo", "medium")
    assert task["reporter_id"] == str(member.id)
    assert await _stored() == [
        (project_id, task["number"], "Fix login", "todo", "medium", str(member.id))
    ]


async def test_title_is_trimmed(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    project_id = await _create_project(db_client, owner, org_id)

    r = await _create(db_client, owner, project_id, title="  Fix login  ")

    assert r.json()["task"]["title"] == "Fix login"


@pytest.mark.parametrize("title", ["", "   ", "x" * 201])
async def test_invalid_title_is_422_and_creates_nothing(db_client: AsyncClient, title: str) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    project_id = await _create_project(db_client, owner, org_id)

    r = await _create(db_client, owner, project_id, title=title)

    assert r.status_code == 422
    assert r.json()["error"] == "invalid_arguments"
    assert [f["field"] for f in r.json()["details"]["fields"]] == ["title"]
    assert await _stored() == []


async def test_title_of_200_characters_is_accepted(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    project_id = await _create_project(db_client, owner, org_id)

    r = await _create(db_client, owner, project_id, title="x" * 200)

    assert r.status_code == 200


async def test_viewer_cannot_create(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    viewer = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    project_id = await _create_project(db_client, owner, org_id)
    await _join(org_id, viewer, Role.VIEWER)

    r = await _create(db_client, viewer, project_id)

    assert r.status_code == 403
    assert r.json()["error"] == "permission_denied"
    assert await _stored() == []


async def test_non_member_gets_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    project_id = await _create_project(db_client, owner, org_id)

    foreign = await _create(db_client, outsider, project_id)
    unknown = await _create(db_client, outsider, str(uuid.uuid4()))

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert await _stored() == []


async def test_unknown_project_is_the_same_not_found_as_a_foreign_one(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    project_id = await _create_project(db_client, owner, org_id)

    unknown = await _create(db_client, owner, str(uuid.uuid4()))
    foreign = await _create(db_client, outsider, project_id)

    assert unknown.status_code == 404
    assert unknown.json()["error"] == "not_found"
    assert unknown.json() == foreign.json()
    assert await _stored() == []


async def test_deleted_project_is_the_same_not_found_as_an_unknown_one(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    project_id = await _create_project(db_client, owner, org_id)
    deleted = await db_client.post(
        "/api/projects.delete", json={"org_id": org_id, "key": "API"}, headers=owner.headers
    )
    assert deleted.status_code == 200

    gone = await _create(db_client, owner, project_id)
    unknown = await _create(db_client, owner, str(uuid.uuid4()))

    assert gone.status_code == 404
    assert gone.json() == unknown.json()
    assert await _stored() == []


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post(
        "/api/tasks.create",
        json={"project_id": str(uuid.uuid4()), "title": "x"},
    )
    assert r.status_code == 401
