import asyncio
import uuid
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership, insert_webhook
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_tasks")]


async def _create_team(c: AsyncClient, user: AuthedUser) -> str:
    r = await c.post(
        "/api/teams.create", json={"name": "Acme", "slug": "acme"}, headers=user.headers
    )
    assert r.status_code == 200
    return str(r.json()["team"]["id"])


async def _create_project(c: AsyncClient, user: AuthedUser, team_id: str) -> str:
    r = await c.post(
        "/api/projects.create",
        json={"team_id": team_id, "name": "Public API", "key": "API"},
        headers=user.headers,
    )
    assert r.status_code == 200
    return str(r.json()["project"]["id"])


async def _join(team_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(team_id), role)
        await commit_session(session)


async def _setup(c: AsyncClient) -> tuple[AuthedUser, str, dict[str, Any]]:
    """An owner, their team's id, and a fresh task ("Fix", version 1) in its project."""
    owner = await register_and_login(c)
    team_id = await _create_team(c, owner)
    project_id = await _create_project(c, owner, team_id)
    r = await c.post(
        "/api/tasks.create", json={"project_id": project_id, "title": "Fix"}, headers=owner.headers
    )
    assert r.status_code == 200
    return owner, team_id, r.json()["task"]


async def _update(c: AsyncClient, user: AuthedUser, task_id: str, **args: object) -> Response:
    return await c.post(
        "/api/tasks.update", json={"task_id": task_id, **args}, headers=user.headers
    )


async def _stored() -> list[tuple[str, str, int]]:
    """Every task row as (title, status, version)."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(text("SELECT title, status, version FROM tasks"))
        return [(t, s, v) for t, s, v in rows]


async def test_updates_the_given_fields_and_returns_the_task_with_its_new_version(
    db_client: AsyncClient,
) -> None:
    owner, _, task = await _setup(db_client)
    assert task["version"] == 1

    r = await _update(
        db_client,
        owner,
        task["id"],
        version=1,
        title="Fix login",
        status="in_progress",
        due_date="2027-01-31",
    )

    assert r.status_code == 200
    out = r.json()["task"]
    assert (out["title"], out["status"], out["priority"], out["due_date"]) == (
        "Fix login",
        "in_progress",
        "medium",
        "2027-01-31",
    )
    assert out["version"] == 2
    assert await _stored() == [("Fix login", "in_progress", 2)]


async def test_the_second_edit_from_the_same_version_is_a_conflict_with_the_current_task(
    db_client: AsyncClient,
) -> None:
    owner, _, task = await _setup(db_client)
    first = await _update(db_client, owner, task["id"], version=1, title="First")

    second = await _update(db_client, owner, task["id"], version=1, title="Second")

    assert first.status_code == 200
    assert second.status_code == 409
    body = second.json()
    assert body["error"] == "task_version_conflict"
    current = body["details"]["task"]
    assert (current["title"], current["version"]) == ("First", 2)
    assert await _stored() == [("First", "todo", 2)]


async def test_concurrent_edits_from_the_same_version_have_exactly_one_winner(
    db_client: AsyncClient,
) -> None:
    owner, _, task = await _setup(db_client)

    results = await asyncio.gather(
        *(_update(db_client, owner, task["id"], version=1, title=f"Edit {i}") for i in range(5))
    )

    statuses = sorted(r.status_code for r in results)
    assert statuses == [200, 409, 409, 409, 409]
    assert {r.json()["error"] for r in results if r.status_code == 409} == {"task_version_conflict"}
    [winner] = [r.json()["task"]["title"] for r in results if r.status_code == 200]
    assert await _stored() == [(winner, "todo", 2)]


async def test_null_clears_assignee_and_due_date_but_is_refused_for_the_title(
    db_client: AsyncClient,
) -> None:
    owner, _, task = await _setup(db_client)
    set_ = await _update(
        db_client,
        owner,
        task["id"],
        version=1,
        assignee_id=str(owner.id),
        due_date="2027-01-31",
    )
    assert set_.status_code == 200

    cleared = await _update(
        db_client, owner, task["id"], version=2, assignee_id=None, due_date=None
    )
    null_title = await _update(db_client, owner, task["id"], version=3, title=None)

    assert cleared.status_code == 200
    assert (cleared.json()["task"]["assignee_id"], cleared.json()["task"]["due_date"]) == (
        None,
        None,
    )
    assert null_title.status_code == 422
    assert [f["field"] for f in null_title.json()["details"]["fields"]] == ["title"]


async def test_viewer_is_refused_and_the_task_stays(db_client: AsyncClient) -> None:
    owner, team_id, task = await _setup(db_client)
    viewer = await register_and_login(db_client)
    await _join(team_id, viewer, Role.VIEWER)

    r = await _update(db_client, viewer, task["id"], version=1, title="Mine")

    assert r.status_code == 403
    assert r.json()["error"] == "permission_denied"
    assert await _stored() == [("Fix", "todo", 1)]


async def test_assigning_a_viewer_is_refused(db_client: AsyncClient) -> None:
    owner, team_id, task = await _setup(db_client)
    viewer = await register_and_login(db_client)
    await _join(team_id, viewer, Role.VIEWER)

    r = await _update(db_client, owner, task["id"], version=1, assignee_id=str(viewer.id))

    assert r.status_code == 409
    assert r.json()["error"] == "invalid_assignee"


async def test_unknown_foreign_and_deleted_tasks_are_the_same_not_found(
    db_client: AsyncClient,
) -> None:
    owner, _, task = await _setup(db_client)
    outsider = await register_and_login(db_client)

    unknown = await _update(db_client, owner, str(uuid.uuid4()), version=1, title="x")
    foreign = await _update(db_client, outsider, task["id"], version=1, title="x")
    deleted = await db_client.post(
        "/api/tasks.delete", json={"task_id": task["id"]}, headers=owner.headers
    )
    assert deleted.status_code == 200
    of_deleted = await _update(db_client, owner, task["id"], version=2, title="x")

    assert unknown.status_code == 404
    assert unknown.json() == foreign.json() == of_deleted.json()


async def test_requires_auth_and_post(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)

    anonymous = await db_client.post(
        "/api/tasks.update", json={"task_id": str(uuid.uuid4()), "version": 1}
    )
    by_get = await db_client.get(
        "/api/tasks.update",
        params={"task_id": str(uuid.uuid4()), "version": 1},
        headers=owner.headers,
    )

    assert (anonymous.status_code, by_get.status_code) == (401, 405)


async def _deliveries() -> list[tuple[str, dict[str, Any]]]:
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text("SELECT event, payload FROM webhook_deliveries ORDER BY created_at")
        )
        return [(e, p) for e, p in rows]


async def _task_audit(team_id: str) -> list[tuple[str, str, dict[str, Any]]]:
    """The team's task audit entries as (action, actor_id, changes), oldest first."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text(
                "SELECT action, actor_id, changes FROM audit_log"
                " WHERE team_id = :o AND entity_type = 'task' ORDER BY created_at, id"
            ),
            {"o": team_id},
        )
        return [(a, str(actor), changes) for a, actor, changes in rows]


async def test_an_update_is_audited_and_queued_but_a_conflict_leaves_no_trace(
    db_client: AsyncClient,
) -> None:
    owner, team_id, task = await _setup(db_client)
    async with get_sessionmaker()() as session:
        await insert_webhook(session, uuid.UUID(team_id), ["task.updated"])
        await commit_session(session)

    await _update(db_client, owner, task["id"], version=1, title="Fix login")
    conflict = await _update(db_client, owner, task["id"], version=1, title="Lost")

    assert conflict.status_code == 409
    audit = await _task_audit(team_id)
    assert [(a, actor) for a, actor, _ in audit] == [
        ("task.created", str(owner.id)),
        ("task.updated", str(owner.id)),
    ]
    assert audit[-1][2] == {
        "key": "API-1",
        "before": {"title": "Fix"},
        "after": {"title": "Fix login"},
    }
    [(event, payload)] = await _deliveries()
    assert (event, payload["title"], payload["version"]) == ("task.updated", "Fix login", 2)
