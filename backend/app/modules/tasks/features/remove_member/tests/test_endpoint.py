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


async def _create(c: AsyncClient, user: AuthedUser) -> str:
    r = await c.post(
        "/api/teams.create", json={"name": "Acme", "slug": "acme"}, headers=user.headers
    )
    assert r.status_code == 200
    return str(r.json()["team"]["id"])


async def _join(team_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(team_id), role)
        await commit_session(session)


async def _remove(c: AsyncClient, actor: AuthedUser, team_id: str, user_id: uuid.UUID) -> Response:
    return await c.post(
        "/api/teams.removeMember",
        json={"team_id": team_id, "user_id": str(user_id)},
        headers=actor.headers,
    )


async def _member_ids(c: AsyncClient, actor: AuthedUser, team_id: str) -> list[str]:
    r = await c.get("/api/teams.listMembers", params={"team_id": team_id}, headers=actor.headers)
    return [m["user_id"] for m in r.json()["members"]]


async def test_owner_removes_a_member_who_then_loses_access(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    team_id = await _create(db_client, owner)
    await _join(team_id, other, Role.CONTRIBUTOR)

    r = await _remove(db_client, owner, team_id, other.id)

    assert r.status_code == 200
    assert r.json() == {"ok": True, "unassigned_tasks": 0}
    assert await _member_ids(db_client, owner, team_id) == [str(owner.id)]
    after = await db_client.get(
        "/api/teams.info", params={"team_id": team_id}, headers=other.headers
    )
    assert after.status_code == 404


async def test_user_who_is_not_a_member_is_404(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    stranger = await register_and_login(db_client)
    team_id = await _create(db_client, owner)

    r = await _remove(db_client, owner, team_id, stranger.id)

    assert r.status_code == 404
    assert r.json()["error"] == "not_found"
    assert await _member_ids(db_client, owner, team_id) == [str(owner.id)]


async def test_the_only_owner_cannot_be_removed(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    team_id = await _create(db_client, owner)
    await _join(team_id, other, Role.CONTRIBUTOR)

    r = await _remove(db_client, owner, team_id, owner.id)

    assert r.status_code == 409
    assert r.json()["error"] == "last_owner"
    assert r.json()["message"] == "A team needs at least one owner."
    assert await _member_ids(db_client, owner, team_id) == [str(owner.id), str(other.id)]


async def test_an_owner_can_be_removed_when_another_owner_remains(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    team_id = await _create(db_client, owner)
    await _join(team_id, other, Role.OWNER)

    r = await _remove(db_client, other, team_id, owner.id)

    assert r.status_code == 200
    assert await _member_ids(db_client, other, team_id) == [str(other.id)]


async def _member_audit(team_id: str) -> list[tuple[str, str, dict[str, object]]]:
    """The team's membership audit entries as (action, actor_id, changes), oldest first."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text(
                "SELECT action, actor_id, changes FROM audit_log"
                " WHERE team_id = :o AND action LIKE 'team.member_%' ORDER BY created_at, id"
            ),
            {"o": team_id},
        )
        return [(a, str(actor), changes) for a, actor, changes in rows]


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_remove_members(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    team_id = await _create(db_client, owner)
    await _join(team_id, other, role)

    remove_self = await _remove(db_client, other, team_id, other.id)
    remove_owner = await _remove(db_client, other, team_id, owner.id)

    for r in (remove_self, remove_owner):
        assert r.status_code == 403
        assert r.json()["error"] == "permission_denied"
    assert await _member_ids(db_client, owner, team_id) == [str(owner.id), str(other.id)]


async def test_non_member_and_unknown_team_are_identical_404s(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create(db_client, owner)

    foreign = await _remove(db_client, outsider, team_id, owner.id)
    unknown = await _remove(db_client, outsider, str(uuid.uuid4()), owner.id)

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()
    assert foreign.json()["error"] == "not_found"
    assert await _member_ids(db_client, owner, team_id) == [str(owner.id)]


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post(
        "/api/teams.removeMember",
        json={"team_id": str(uuid.uuid4()), "user_id": str(uuid.uuid4())},
    )
    assert r.status_code == 401


async def test_removal_is_audited_and_a_refused_removal_is_not(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    team_id = await _create(db_client, owner)
    await _join(team_id, other, Role.VIEWER)

    await _remove(db_client, owner, team_id, other.id)
    refused = await _remove(db_client, owner, team_id, owner.id)

    assert refused.status_code == 409
    assert await _member_audit(team_id) == [
        (
            "team.member_removed",
            str(owner.id),
            {"user_id": str(other.id), "before": {"role": "viewer"}},
        )
    ]


async def _project(c: AsyncClient, owner: AuthedUser, team_id: str, key: str) -> str:
    r = await c.post(
        "/api/projects.create",
        json={"team_id": team_id, "name": f"Project {key}", "key": key},
        headers=owner.headers,
    )
    assert r.status_code == 200
    return str(r.json()["project"]["id"])


async def _task(
    c: AsyncClient,
    owner: AuthedUser,
    project_id: str,
    title: str,
    assignee: AuthedUser,
    status: str,
) -> None:
    r = await c.post(
        "/api/tasks.create",
        json={"project_id": project_id, "title": title, "assignee_id": str(assignee.id)},
        headers=owner.headers,
    )
    assert r.status_code == 200
    if status != "todo":
        task = r.json()["task"]
        r = await c.post(
            "/api/tasks.update",
            json={"task_id": task["id"], "version": task["version"], "status": status},
            headers=owner.headers,
        )
        assert r.status_code == 200


async def _assignees() -> dict[str, tuple[str | None, int]]:
    """Every task's (assignee id, version), by title."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(text("SELECT title, assignee_id, version FROM tasks"))
        return {t: (str(a) if a else None, v) for t, a, v in rows}


async def _unassign_audit(team_id: str) -> list[tuple[str, dict[str, object]]]:
    """The team's audit entries that took an assignee off a task, as (actor_id, changes)."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text(
                "SELECT actor_id, changes FROM audit_log WHERE team_id = :o"
                " AND action = 'task.updated' AND changes -> 'after' ? 'assignee_id'"
                " AND changes -> 'after' ->> 'assignee_id' IS NULL ORDER BY changes ->> 'key'"
            ),
            {"o": team_id},
        )
        return [(str(actor), changes) for actor, changes in rows]


async def _webhook_payloads() -> list[dict[str, Any]]:
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text(
                "SELECT payload FROM webhook_deliveries WHERE event = 'task.updated'"
                " AND payload -> 'changes' -> 'after' ? 'assignee_id' ORDER BY payload ->> 'key'"
            )
        )
        return [p for (p,) in rows]


async def test_the_removed_members_open_tasks_in_the_team_become_unassigned(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    team_id = await _create(db_client, owner)
    await _join(team_id, other, Role.CONTRIBUTOR)
    project_id = await _project(db_client, owner, team_id, "API")
    await _task(db_client, owner, project_id, "Todo", other, "todo")
    await _task(db_client, owner, project_id, "Doing", other, "in_progress")
    await _task(db_client, owner, project_id, "Done", other, "done")
    await _task(db_client, owner, project_id, "Owner's", owner, "todo")
    r = await db_client.post(
        "/api/teams.create", json={"name": "Beta", "slug": "beta"}, headers=owner.headers
    )
    beta_id = str(r.json()["team"]["id"])
    await _join(beta_id, other, Role.CONTRIBUTOR)
    await _task(
        db_client, owner, await _project(db_client, owner, beta_id, "BET"), "Beta", other, "todo"
    )
    before = await _assignees()
    async with get_sessionmaker()() as session:
        await insert_webhook(session, uuid.UUID(team_id), ["task.updated"])
        await commit_session(session)

    r = await _remove(db_client, owner, team_id, other.id)

    assert r.status_code == 200
    assert r.json() == {"ok": True, "unassigned_tasks": 2}
    after = await _assignees()
    assert after == {
        "Todo": (None, before["Todo"][1] + 1),
        "Doing": (None, before["Doing"][1] + 1),
        "Done": before["Done"],
        "Owner's": before["Owner's"],
        "Beta": before["Beta"],
    }
    assert await _unassign_audit(team_id) == [
        (
            str(owner.id),
            {"key": key, "before": {"assignee_id": str(other.id)}, "after": {"assignee_id": None}},
        )
        for key in ("API-1", "API-2")
    ]
    payloads = await _webhook_payloads()
    assert [(p["key"], p["assignee_id"], p["version"]) for p in payloads] == [
        ("API-1", None, after["Todo"][1]),
        ("API-2", None, after["Doing"][1]),
    ]


async def test_a_refused_removal_unassigns_nothing(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create(db_client, owner)
    project_id = await _project(db_client, owner, team_id, "API")
    await _task(db_client, owner, project_id, "Mine", owner, "todo")
    before = await _assignees()

    r = await _remove(db_client, owner, team_id, owner.id)

    assert r.status_code == 409
    assert await _assignees() == before
