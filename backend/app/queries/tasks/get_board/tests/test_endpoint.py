import uuid

import pytest
from httpx import AsyncClient, Response

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_tasks")]


async def _setup(c: AsyncClient) -> tuple[AuthedUser, str, str]:
    """An owner, their org's id and a project with tasks API-1..3, API-2 moved to done."""
    owner = await register_and_login(c)
    r = await c.post(
        "/api/orgs.create", json={"name": "Acme", "slug": "acme"}, headers=owner.headers
    )
    org_id = r.json()["org"]["id"]
    r = await c.post(
        "/api/projects.create",
        json={"org_id": org_id, "name": "Public API", "key": "API"},
        headers=owner.headers,
    )
    project_id = r.json()["project"]["id"]
    ids = []
    for i in (1, 2, 3):
        r = await c.post(
            "/api/tasks.create",
            json={"project_id": project_id, "title": f"Task {i}", "assignee_id": str(owner.id)},
            headers=owner.headers,
        )
        ids.append(r.json()["task"]["id"])
    r = await c.post(
        "/api/tasks.move",
        json={"task_id": ids[1], "status": "done", "position": 0},
        headers=owner.headers,
    )
    assert r.status_code == 200
    return owner, org_id, project_id


async def _board(c: AsyncClient, user: AuthedUser, project_id: str) -> Response:
    return await c.get("/api/tasks.board", params={"project_id": project_id}, headers=user.headers)


async def test_a_viewer_sees_the_board_in_order_with_names(db_client: AsyncClient) -> None:
    owner, org_id, project_id = await _setup(db_client)
    viewer = await register_and_login(db_client)
    async with get_sessionmaker()() as session:
        await insert_membership(session, viewer.id, uuid.UUID(org_id), Role.VIEWER)
        await commit_session(session)

    r = await _board(db_client, viewer, project_id)

    assert r.status_code == 200
    body = r.json()
    assert body["has_more"] is False
    assert [(t["key"], t["status"], t["position"]) for t in body["tasks"]] == [
        ("API-1", "todo", 0),
        ("API-3", "todo", 1),
        ("API-2", "done", 0),
    ]
    assert body["tasks"][0]["assignee"] == {"id": str(owner.id), "name": "Al"}


async def test_unknown_and_foreign_projects_are_the_same_not_found(db_client: AsyncClient) -> None:
    owner, _, project_id = await _setup(db_client)
    outsider = await register_and_login(db_client)

    unknown = await _board(db_client, owner, str(uuid.uuid4()))
    foreign = await _board(db_client, outsider, project_id)

    assert unknown.status_code == 404
    assert unknown.json() == foreign.json()


async def test_requires_auth_and_get(db_client: AsyncClient) -> None:
    owner, _, project_id = await _setup(db_client)

    anonymous = await db_client.get("/api/tasks.board", params={"project_id": project_id})
    by_post = await db_client.post(
        "/api/tasks.board", json={"project_id": project_id}, headers=owner.headers
    )

    assert (anonymous.status_code, by_post.status_code) == (401, 405)
