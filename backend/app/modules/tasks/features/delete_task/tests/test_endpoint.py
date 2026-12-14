import uuid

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


async def _create_task(
    c: AsyncClient, user: AuthedUser, project_id: str, title: str = "Fix"
) -> str:
    r = await c.post(
        "/api/tasks.create", json={"project_id": project_id, "title": title}, headers=user.headers
    )
    assert r.status_code == 200
    return str(r.json()["task"]["id"])


async def _delete(c: AsyncClient, user: AuthedUser, task_id: str) -> Response:
    return await c.post("/api/tasks.delete", json={"task_id": task_id}, headers=user.headers)


async def _stored() -> list[tuple[str, bool]]:
    """Every task row, deleted ones too, as (title, is deleted), oldest first."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text("SELECT title, deleted_at IS NOT NULL FROM tasks ORDER BY number")
        )
        return [(t, d) for t, d in rows]


@pytest.mark.parametrize("role", [Role.OWNER, Role.CONTRIBUTOR])
async def test_contributor_and_owner_delete_a_task_which_is_hidden_not_erased(
    db_client: AsyncClient, role: Role
) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    project_id = await _create_project(db_client, owner, team_id)
    doomed = await _create_task(db_client, owner, project_id, "Doomed")
    await _create_task(db_client, owner, project_id, "Kept")
    member = owner
    if role is not Role.OWNER:
        member = await register_and_login(db_client)
        await _join(team_id, member, role)

    r = await _delete(db_client, member, doomed)

    assert r.status_code == 200
    assert r.json() == {"ok": True}
    assert await _stored() == [("Doomed", True), ("Kept", False)]


async def test_deleting_twice_is_not_found_the_second_time(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    project_id = await _create_project(db_client, owner, await _create_team(db_client, owner))
    task_id = await _create_task(db_client, owner, project_id)
    assert (await _delete(db_client, owner, task_id)).status_code == 200

    again = await _delete(db_client, owner, task_id)

    assert again.status_code == 404
    assert again.json()["error"] == "not_found"


async def test_viewer_is_refused_and_the_task_stays(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    viewer = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    task_id = await _create_task(db_client, owner, await _create_project(db_client, owner, team_id))
    await _join(team_id, viewer, Role.VIEWER)

    r = await _delete(db_client, viewer, task_id)

    assert r.status_code == 403
    assert r.json()["error"] == "permission_denied"
    assert await _stored() == [("Fix", False)]


async def test_unknown_foreign_and_deleted_project_tasks_are_the_same_not_found(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    task_id = await _create_task(db_client, owner, await _create_project(db_client, owner, team_id))

    unknown = await _delete(db_client, owner, str(uuid.uuid4()))
    foreign = await _delete(db_client, outsider, task_id)
    deleted = await db_client.post(
        "/api/projects.delete", json={"team_id": team_id, "key": "API"}, headers=owner.headers
    )
    assert deleted.status_code == 200
    in_deleted_project = await _delete(db_client, owner, task_id)

    assert unknown.status_code == 404
    assert unknown.json() == foreign.json() == in_deleted_project.json()
    assert await _stored() == [("Fix", False)]


async def test_malformed_id_is_422(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)

    r = await _delete(db_client, owner, "not-a-uuid")

    assert r.status_code == 422
    assert [f["field"] for f in r.json()["details"]["fields"]] == ["task_id"]


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post("/api/tasks.delete", json={"task_id": str(uuid.uuid4())})

    assert r.status_code == 401


async def test_get_is_not_allowed(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)

    r = await db_client.get(
        "/api/tasks.delete", params={"task_id": str(uuid.uuid4())}, headers=owner.headers
    )

    assert r.status_code == 405


async def _deliveries() -> list[tuple[str, dict[str, object]]]:
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text("SELECT event, payload FROM webhook_deliveries ORDER BY created_at")
        )
        return [(e, p) for e, p in rows]


async def _subscribe(team_id: str, events: list[str]) -> None:
    async with get_sessionmaker()() as session:
        await insert_webhook(session, uuid.UUID(team_id), events)
        await commit_session(session)


async def test_deleting_queues_a_task_deleted_delivery_for_subscribed_webhooks(
    db_client: AsyncClient,
) -> None:
    user = await register_and_login(db_client)
    team_id = await _create_team(db_client, user)
    project_id = await _create_project(db_client, user, team_id)
    task_id = await _create_task(db_client, user, project_id)
    await _subscribe(team_id, ["task.deleted"])

    await _delete(db_client, user, task_id)

    [(event, payload)] = await _deliveries()
    assert event == "task.deleted"
    assert (payload["id"], payload["key"]) == (task_id, "API-1")


async def _task_audit(team_id: str) -> list[tuple[str, str, str, dict[str, object]]]:
    """The team's task audit entries as (action, actor_id, entity_id, changes), oldest first."""
    async with get_sessionmaker()() as session:
        rows = await session.execute(
            text(
                "SELECT action, actor_id, entity_id, changes FROM audit_log"
                " WHERE team_id = :o AND entity_type = 'task' ORDER BY created_at, id"
            ),
            {"o": team_id},
        )
        return [(a, str(actor), str(e), changes) for a, actor, e, changes in rows]


async def test_delete_is_audited_and_refusals_leave_no_entry(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    viewer = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    task_id = await _create_task(db_client, owner, await _create_project(db_client, owner, team_id))
    await _join(team_id, viewer, Role.VIEWER)

    refused = await _delete(db_client, viewer, task_id)
    deleted = await _delete(db_client, owner, task_id)
    again = await _delete(db_client, owner, task_id)

    assert (refused.status_code, deleted.status_code, again.status_code) == (403, 200, 404)
    audit = await _task_audit(team_id)
    assert [(a, actor, e) for a, actor, e, _ in audit] == [
        ("task.created", str(owner.id), task_id),
        ("task.deleted", str(owner.id), task_id),
    ]
    assert audit[-1][3] == {"before": {"key": "API-1", "title": "Fix"}}
