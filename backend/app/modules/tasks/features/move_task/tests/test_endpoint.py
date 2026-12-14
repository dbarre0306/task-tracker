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


async def _setup(c: AsyncClient, count: int) -> tuple[AuthedUser, str, list[dict[str, Any]]]:
    """An owner, their team's id, and `count` new tasks (API-1, API-2, ...) all in to-do."""
    owner = await register_and_login(c)
    r = await c.post(
        "/api/teams.create", json={"name": "Acme", "slug": "acme"}, headers=owner.headers
    )
    team_id = str(r.json()["team"]["id"])
    r = await c.post(
        "/api/projects.create",
        json={"team_id": team_id, "name": "Public API", "key": "API"},
        headers=owner.headers,
    )
    project_id = r.json()["project"]["id"]
    created = []
    for i in range(1, count + 1):
        r = await c.post(
            "/api/tasks.create",
            json={"project_id": project_id, "title": f"Task {i}"},
            headers=owner.headers,
        )
        assert r.status_code == 200
        created.append(r.json()["task"])
    return owner, team_id, created


async def _move(
    c: AsyncClient, user: AuthedUser, task_id: str, status: str, position: int
) -> Response:
    return await c.post(
        "/api/tasks.move",
        json={"task_id": task_id, "status": status, "position": position},
        headers=user.headers,
    )


async def _columns() -> dict[str, list[tuple[str, int]]]:
    """Every live task's (key, position) by status, in board order."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text(
                "SELECT status, key, position FROM tasks WHERE deleted_at IS NULL"
                " ORDER BY status, position, number"
            )
        )
        columns: dict[str, list[tuple[str, int]]] = {}
        for status, key, position in rows:
            columns.setdefault(status, []).append((key, position))
        return columns


async def test_new_tasks_line_up_at_the_bottom_of_to_do(db_client: AsyncClient) -> None:
    _, _, created = await _setup(db_client, 3)

    assert await _columns() == {"todo": [("API-1", 0), ("API-2", 1), ("API-3", 2)]}


async def test_moves_within_and_between_columns_and_returns_the_task(
    db_client: AsyncClient,
) -> None:
    owner, _, (t1, t2, t3) = await _setup(db_client, 3)

    down = await _move(db_client, owner, t1["id"], "todo", 2)
    across = await _move(db_client, owner, t3["id"], "in_progress", 0)

    assert down.status_code == 200
    out = across.json()["task"]
    assert (out["key"], out["status"], out["position"], out["version"]) == (
        "API-3",
        "in_progress",
        0,
        2,
    )
    assert await _columns() == {
        "todo": [("API-2", 0), ("API-1", 1)],
        "in_progress": [("API-3", 0)],
    }


async def test_shifted_neighbours_keep_their_version_so_their_edits_still_save(
    db_client: AsyncClient,
) -> None:
    owner, _, (t1, t2) = await _setup(db_client, 2)
    await _move(db_client, owner, t2["id"], "todo", 0)

    edit = await db_client.post(
        "/api/tasks.update",
        json={"task_id": t1["id"], "version": 1, "title": "Still mine"},
        headers=owner.headers,
    )

    assert edit.status_code == 200


async def test_changing_the_status_in_an_edit_puts_the_task_at_the_bottom_of_that_column(
    db_client: AsyncClient,
) -> None:
    owner, _, (t1, t2, t3) = await _setup(db_client, 3)
    await _move(db_client, owner, t1["id"], "in_progress", 0)

    edit = await db_client.post(
        "/api/tasks.update",
        json={"task_id": t3["id"], "version": 1, "status": "in_progress"},
        headers=owner.headers,
    )

    assert edit.status_code == 200
    assert (await _columns())["in_progress"] == [("API-1", 0), ("API-3", 1)]


async def test_finishing_a_task_takes_it_out_of_the_positions(db_client: AsyncClient) -> None:
    owner, _, (t1, t2, t3) = await _setup(db_client, 3)

    moved = await _move(db_client, owner, t1["id"], "done", 5)
    await db_client.post(
        "/api/tasks.update",
        json={"task_id": t2["id"], "version": 1, "status": "cancelled"},
        headers=owner.headers,
    )

    assert moved.json()["task"]["position"] is None
    assert await _columns() == {
        "cancelled": [("API-2", None)],
        "done": [("API-1", None)],
        # The move renumbered to-do; the edit leaves a gap, as edits do.
        "todo": [("API-3", 1)],
    }


async def test_concurrent_moves_within_a_column_keep_positions_contiguous_and_unique(
    db_client: AsyncClient,
) -> None:
    owner, _, created = await _setup(db_client, 8)

    results = await asyncio.gather(
        *(_move(db_client, owner, t["id"], "todo", (i * 3) % 8) for i, t in enumerate(created))
    )

    assert [r.status_code for r in results] == [200] * 8
    todo = (await _columns())["todo"]
    assert sorted(key for key, _ in todo) == sorted(t["key"] for t in created)
    assert [position for _, position in todo] == list(range(8))


async def test_concurrent_moves_into_one_empty_column_never_share_a_place(
    db_client: AsyncClient,
) -> None:
    owner, _, created = await _setup(db_client, 6)

    results = await asyncio.gather(
        *(_move(db_client, owner, t["id"], "in_progress", 0) for t in created)
    )

    assert [r.status_code for r in results] == [200] * 6
    columns = await _columns()
    assert "todo" not in columns
    assert [position for _, position in columns["in_progress"]] == list(range(6))


async def test_viewer_is_refused_and_the_board_stays(db_client: AsyncClient) -> None:
    owner, team_id, (t1, _) = await _setup(db_client, 2)
    viewer = await register_and_login(db_client)
    async with get_sessionmaker()() as session:
        await insert_membership(session, viewer.id, uuid.UUID(team_id), Role.VIEWER)
        await commit_session(session)

    r = await _move(db_client, viewer, t1["id"], "done", 0)

    assert (r.status_code, r.json()["error"]) == (403, "permission_denied")
    assert await _columns() == {"todo": [("API-1", 0), ("API-2", 1)]}


async def test_unknown_foreign_and_deleted_tasks_are_the_same_not_found(
    db_client: AsyncClient,
) -> None:
    owner, _, (t1,) = await _setup(db_client, 1)
    outsider = await register_and_login(db_client)

    unknown = await _move(db_client, owner, str(uuid.uuid4()), "done", 0)
    foreign = await _move(db_client, outsider, t1["id"], "done", 0)
    await db_client.post("/api/tasks.delete", json={"task_id": t1["id"]}, headers=owner.headers)
    of_deleted = await _move(db_client, owner, t1["id"], "done", 0)

    assert unknown.status_code == 404
    assert unknown.json() == foreign.json() == of_deleted.json()


async def test_validates_the_arguments_and_requires_auth_and_post(db_client: AsyncClient) -> None:
    owner, _, (t1,) = await _setup(db_client, 1)

    negative = await _move(db_client, owner, t1["id"], "todo", -1)
    bad_status = await _move(db_client, owner, t1["id"], "blocked", 0)
    anonymous = await db_client.post(
        "/api/tasks.move", json={"task_id": t1["id"], "status": "done", "position": 0}
    )
    by_get = await db_client.get(
        "/api/tasks.move",
        params={"task_id": t1["id"], "status": "done", "position": 0},
        headers=owner.headers,
    )

    assert (negative.status_code, bad_status.status_code) == (422, 422)
    assert (anonymous.status_code, by_get.status_code) == (401, 405)


async def test_a_move_is_audited_and_queued(db_client: AsyncClient) -> None:
    owner, team_id, (_, t2) = await _setup(db_client, 2)
    async with get_sessionmaker()() as session:
        await insert_webhook(session, uuid.UUID(team_id), ["task.updated"])
        await commit_session(session)

    await _move(db_client, owner, t2["id"], "done", 0)

    async with get_sessionmaker()() as session:
        audit = (
            await session.execute(text("SELECT changes FROM audit_log WHERE action = 'task.moved'"))
        ).scalar_one()
        event, payload = (
            await session.execute(text("SELECT event, payload FROM webhook_deliveries"))
        ).one()
    assert audit == {
        "key": "API-2",
        "before": {"status": "todo", "position": 1},
        "after": {"status": "done", "position": None},
    }
    assert (event, payload["key"], payload["status"], payload["version"]) == (
        "task.updated",
        "API-2",
        "done",
        2,
    )


async def _assigned_tasks(
    c: AsyncClient, owner: AuthedUser, team_id: str, key: str, count: int
) -> list[dict[str, Any]]:
    """A new project `key` in the team with `count` to-do tasks, all assigned to the owner."""
    r = await c.post(
        "/api/projects.create",
        json={"team_id": team_id, "name": f"Project {key}", "key": key},
        headers=owner.headers,
    )
    project_id = r.json()["project"]["id"]
    created = []
    for i in range(count):
        r = await c.post(
            "/api/tasks.create",
            json={"project_id": project_id, "title": f"Task {i}", "assignee_id": str(owner.id)},
            headers=owner.headers,
        )
        created.append(r.json()["task"])
    return created


async def _set_wip_limit(c: AsyncClient, owner: AuthedUser, team_id: str, limit: int) -> None:
    r = await c.post(
        "/api/teams.setMemberWipLimit",
        json={"team_id": team_id, "user_id": str(owner.id), "wip_limit": limit},
        headers=owner.headers,
    )
    assert r.status_code == 200


async def _in_progress_count() -> int:
    async with get_sessionmaker()() as session:
        return int(
            (
                await session.execute(
                    text("SELECT count(*) FROM tasks WHERE status = 'in_progress'")
                )
            ).scalar_one()
        )


async def test_five_concurrent_moves_with_limit_3_and_2_in_progress_only_one_wins(
    db_client: AsyncClient,
) -> None:
    owner, team_id, _ = await _setup(db_client, 0)
    tasks = await _assigned_tasks(db_client, owner, team_id, "WEB", 7)
    await _set_wip_limit(db_client, owner, team_id, 3)
    for t in tasks[:2]:
        assert (await _move(db_client, owner, t["id"], "in_progress", 0)).status_code == 200

    results = await asyncio.gather(
        *(_move(db_client, owner, t["id"], "in_progress", 0) for t in tasks[2:])
    )

    assert sorted(r.status_code for r in results) == [200, 409, 409, 409, 409]
    refused = [r.json() for r in results if r.status_code == 409]
    assert {
        (b["error"], b["details"]["wip_limit"], b["details"]["in_progress"]) for b in refused
    } == {("wip_limit_exceeded", 3, 3)}
    assert await _in_progress_count() == 3


async def test_the_limit_holds_across_the_teams_projects_under_concurrent_moves(
    db_client: AsyncClient,
) -> None:
    owner, team_id, _ = await _setup(db_client, 0)
    web = await _assigned_tasks(db_client, owner, team_id, "WEB", 3)
    app = await _assigned_tasks(db_client, owner, team_id, "APP", 3)
    await _set_wip_limit(db_client, owner, team_id, 3)

    results = await asyncio.gather(
        *(_move(db_client, owner, t["id"], "in_progress", 0) for t in web + app)
    )

    assert sorted(r.status_code for r in results) == [200, 200, 200, 409, 409, 409]
    assert await _in_progress_count() == 3


async def test_a_refused_move_leaves_the_board_as_it_was(db_client: AsyncClient) -> None:
    owner, team_id, _ = await _setup(db_client, 0)
    t1, t2 = await _assigned_tasks(db_client, owner, team_id, "WEB", 2)
    await _set_wip_limit(db_client, owner, team_id, 1)
    await _move(db_client, owner, t1["id"], "in_progress", 0)
    before = await _columns()

    r = await _move(db_client, owner, t2["id"], "in_progress", 0)

    assert (r.status_code, r.json()["error"]) == (409, "wip_limit_exceeded")
    assert r.json()["message"] == (
        "The assignee already has 1 task in progress, and their limit is 1."
    )
    assert await _columns() == before


async def test_tasks_in_progress_in_a_deleted_project_no_longer_count(
    db_client: AsyncClient,
) -> None:
    owner, team_id, _ = await _setup(db_client, 0)
    (old,) = await _assigned_tasks(db_client, owner, team_id, "OLD", 1)
    (new,) = await _assigned_tasks(db_client, owner, team_id, "WEB", 1)
    await _set_wip_limit(db_client, owner, team_id, 1)
    await _move(db_client, owner, old["id"], "in_progress", 0)
    await db_client.post(
        "/api/projects.delete", json={"team_id": team_id, "key": "OLD"}, headers=owner.headers
    )

    r = await _move(db_client, owner, new["id"], "in_progress", 0)

    assert r.status_code == 200


async def test_editing_a_task_into_progress_at_the_limit_is_refused(
    db_client: AsyncClient,
) -> None:
    owner, team_id, _ = await _setup(db_client, 0)
    t1, t2 = await _assigned_tasks(db_client, owner, team_id, "WEB", 2)
    await _set_wip_limit(db_client, owner, team_id, 1)
    await _move(db_client, owner, t1["id"], "in_progress", 0)

    r = await db_client.post(
        "/api/tasks.update",
        json={"task_id": t2["id"], "version": t2["version"], "status": "in_progress"},
        headers=owner.headers,
    )

    assert (r.status_code, r.json()["error"]) == (409, "wip_limit_exceeded")
    assert await _in_progress_count() == 1


async def test_a_task_moved_to_done_by_mistake_can_be_moved_back(db_client: AsyncClient) -> None:
    owner, _, (t1, t2) = await _setup(db_client, 2)
    await _move(db_client, owner, t1["id"], "done", 0)

    back = await _move(db_client, owner, t1["id"], "todo", 0)
    via_edit = await _move(db_client, owner, t2["id"], "cancelled", 0)
    edit_back = await db_client.post(
        "/api/tasks.update",
        json={"task_id": t2["id"], "version": via_edit.json()["task"]["version"], "status": "todo"},
        headers=owner.headers,
    )

    assert (back.status_code, edit_back.status_code) == (200, 200), (back.text, edit_back.text)
    assert (await _columns())["todo"] == [("API-1", 0), ("API-2", 1)]
