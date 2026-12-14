import uuid

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_tasks")]


async def _setup(c: AsyncClient) -> tuple[AuthedUser, str, str]:
    """An owner, their team's id and a project with tasks API-1..3, API-2 moved to done."""
    owner = await register_and_login(c)
    r = await c.post(
        "/api/teams.create", json={"name": "Acme", "slug": "acme"}, headers=owner.headers
    )
    team_id = r.json()["team"]["id"]
    r = await c.post(
        "/api/projects.create",
        json={"team_id": team_id, "name": "Public API", "key": "API"},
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
    return owner, team_id, project_id


async def _board(c: AsyncClient, user: AuthedUser, project_id: str) -> Response:
    return await c.get("/api/tasks.board", params={"project_id": project_id}, headers=user.headers)


async def test_a_viewer_sees_the_board_in_order_with_names(db_client: AsyncClient) -> None:
    owner, team_id, project_id = await _setup(db_client)
    viewer = await register_and_login(db_client)
    async with get_sessionmaker()() as session:
        await insert_membership(session, viewer.id, uuid.UUID(team_id), Role.VIEWER)
        await commit_session(session)

    r = await _board(db_client, viewer, project_id)

    assert r.status_code == 200
    body = r.json()
    assert body["finished_shown_days"] == 14
    assert body["columns"] == [
        {"status": "todo", "total": 2, "older": 0},
        {"status": "in_progress", "total": 0, "older": 0},
        {"status": "done", "total": 1, "older": 0},
        {"status": "cancelled", "total": 0, "older": 0},
    ]
    assert [(t["key"], t["status"], t["position"]) for t in body["tasks"]] == [
        ("API-1", "todo", 0),
        ("API-3", "todo", 1),
        ("API-2", "done", None),
    ]
    assert body["tasks"][0]["assignee"] == {"id": str(owner.id), "name": "Al"}


async def test_a_column_sends_up_to_its_limit_and_old_finished_tasks_leave_the_board(
    db_client: AsyncClient,
) -> None:
    owner, _, project_id = await _setup(db_client)
    async with get_sessionmaker()() as session:
        await session.execute(
            text("UPDATE tasks SET finished_at = now() - interval '15 days' WHERE key = 'API-2'")
        )
        await commit_session(session)

    r = await db_client.get(
        "/api/tasks.board",
        params={"project_id": project_id, "limit_todo": 1},
        headers=owner.headers,
    )

    body = r.json()
    assert [t["key"] for t in body["tasks"]] == ["API-1"]
    assert body["columns"][0] == {"status": "todo", "total": 2, "older": 0}
    assert body["columns"][2] == {"status": "done", "total": 0, "older": 1}


async def test_a_column_limit_must_be_1_to_500(db_client: AsyncClient) -> None:
    owner, _, project_id = await _setup(db_client)

    r = await db_client.get(
        "/api/tasks.board",
        params={"project_id": project_id, "limit_done": 501},
        headers=owner.headers,
    )

    assert r.status_code == 422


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
