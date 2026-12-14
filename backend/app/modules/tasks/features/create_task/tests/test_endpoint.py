import asyncio
import uuid

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership, insert_webhook
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_tasks")]


async def _create_team(c: AsyncClient, user: AuthedUser, slug: str = "acme") -> str:
    r = await c.post("/api/teams.create", json={"name": "Acme", "slug": slug}, headers=user.headers)
    assert r.status_code == 200
    return str(r.json()["team"]["id"])


async def _create_project(c: AsyncClient, user: AuthedUser, team_id: str, key: str = "API") -> str:
    """Create the project and return its id."""
    r = await c.post(
        "/api/projects.create",
        json={"team_id": team_id, "name": "Public API", "key": key},
        headers=user.headers,
    )
    assert r.status_code == 200
    return str(r.json()["project"]["id"])


async def _join(team_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(team_id), role)
        await commit_session(session)


async def _create(
    c: AsyncClient,
    user: AuthedUser,
    project_id: str,
    title: str = "Fix login",
    **optional: object,
) -> Response:
    return await c.post(
        "/api/tasks.create",
        json={"project_id": project_id, "title": title, **optional},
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
    team_id = await _create_team(db_client, owner)
    project_id = await _create_project(db_client, owner, team_id)
    member = owner
    if role is not Role.OWNER:
        member = await register_and_login(db_client)
        await _join(team_id, member, role)

    r = await _create(db_client, member, project_id)

    assert r.status_code == 200
    task = r.json()["task"]
    assert uuid.UUID(task["id"])
    assert (task["project_id"], task["title"]) == (project_id, "Fix login")
    assert task["key"] == f"API-{task['number']}"
    assert (task["status"], task["priority"]) == ("todo", "medium")
    assert task["reporter_id"] == str(member.id)
    assert await _stored() == [
        (project_id, task["number"], "Fix login", "todo", "medium", str(member.id))
    ]


async def _project_for(c: AsyncClient) -> tuple[AuthedUser, str, str]:
    owner = await register_and_login(c)
    team_id = await _create_team(c, owner)
    return owner, team_id, await _create_project(c, owner, team_id)


async def test_optional_details_are_stored_and_returned(db_client: AsyncClient) -> None:
    owner, team_id, project_id = await _project_for(db_client)
    teammate = await register_and_login(db_client)
    await _join(team_id, teammate, Role.CONTRIBUTOR)

    r = await _create(
        db_client,
        owner,
        project_id,
        description="Users get a 500",
        priority="urgent",
        assignee_id=str(teammate.id),
        due_date="2027-01-31",
    )

    assert r.status_code == 200
    task = r.json()["task"]
    assert task["description"] == "Users get a 500"
    assert task["priority"] == "urgent"
    assert task["assignee_id"] == str(teammate.id)
    assert task["due_date"] == "2027-01-31"
    async with get_sessionmaker()() as session:
        row = (
            await session.execute(
                text("SELECT description, priority, assignee_id, due_date FROM tasks")
            )
        ).one()
    assert (row[0], row[1], str(row[2]), str(row[3])) == (
        "Users get a 500",
        "urgent",
        str(teammate.id),
        "2027-01-31",
    )


async def test_leaving_the_optional_details_out_uses_the_defaults(
    db_client: AsyncClient,
) -> None:
    owner, _, project_id = await _project_for(db_client)

    task = (await _create(db_client, owner, project_id)).json()["task"]

    assert (task["description"], task["priority"], task["assignee_id"], task["due_date"]) == (
        "",
        "medium",
        None,
        None,
    )


@pytest.mark.parametrize(
    ("field", "value"),
    [("priority", "critical"), ("due_date", "not-a-date"), ("due_date", "2027-02-30")],
)
async def test_invalid_optional_detail_is_422_naming_the_field(
    db_client: AsyncClient, field: str, value: str
) -> None:
    owner, _, project_id = await _project_for(db_client)

    r = await _create(db_client, owner, project_id, **{field: value})

    assert r.status_code == 422
    assert [f["field"] for f in r.json()["details"]["fields"]] == [field]
    assert await _stored() == []


async def test_invalid_priority_message_lists_the_valid_ones(db_client: AsyncClient) -> None:
    owner, _, project_id = await _project_for(db_client)

    r = await _create(db_client, owner, project_id, priority="critical")

    message = r.json()["details"]["fields"][0]["message"]
    assert all(p in message for p in ("low", "medium", "high", "urgent"))


@pytest.mark.parametrize("role", [None, Role.VIEWER])
async def test_assignee_who_cannot_work_on_tasks_is_rejected_and_nothing_is_created(
    db_client: AsyncClient, role: Role | None
) -> None:
    owner, team_id, project_id = await _project_for(db_client)
    assignee = await register_and_login(db_client)
    if role is not None:
        await _join(team_id, assignee, role)

    r = await _create(db_client, owner, project_id, assignee_id=str(assignee.id))

    assert r.status_code == 409
    assert r.json()["error"] == "invalid_assignee"
    assert await _stored() == []


async def test_title_is_trimmed(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    project_id = await _create_project(db_client, owner, team_id)

    r = await _create(db_client, owner, project_id, title="  Fix login  ")

    assert r.json()["task"]["title"] == "Fix login"


@pytest.mark.parametrize("title", ["", "   ", "x" * 201])
async def test_invalid_title_is_422_and_creates_nothing(db_client: AsyncClient, title: str) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    project_id = await _create_project(db_client, owner, team_id)

    r = await _create(db_client, owner, project_id, title=title)

    assert r.status_code == 422
    assert r.json()["error"] == "invalid_arguments"
    assert [f["field"] for f in r.json()["details"]["fields"]] == ["title"]
    assert await _stored() == []


async def test_title_of_200_characters_is_accepted(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    project_id = await _create_project(db_client, owner, team_id)

    r = await _create(db_client, owner, project_id, title="x" * 200)

    assert r.status_code == 200


async def test_viewer_cannot_create(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    viewer = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    project_id = await _create_project(db_client, owner, team_id)
    await _join(team_id, viewer, Role.VIEWER)

    r = await _create(db_client, viewer, project_id)

    assert r.status_code == 403
    assert r.json()["error"] == "permission_denied"
    assert await _stored() == []


async def test_non_member_gets_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    project_id = await _create_project(db_client, owner, team_id)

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
    team_id = await _create_team(db_client, owner)
    project_id = await _create_project(db_client, owner, team_id)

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
    team_id = await _create_team(db_client, owner)
    project_id = await _create_project(db_client, owner, team_id)
    deleted = await db_client.post(
        "/api/projects.delete", json={"team_id": team_id, "key": "API"}, headers=owner.headers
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


async def test_twenty_tasks_created_at_once_get_the_numbers_1_to_20(
    db_client: AsyncClient,
) -> None:
    owner, _, project_id = await _project_for(db_client)

    responses = await asyncio.gather(
        *(_create(db_client, owner, project_id, f"Task {i}") for i in range(20))
    )

    assert [r.status_code for r in responses] == [200] * 20
    numbers = sorted(r.json()["task"]["number"] for r in responses)
    assert numbers == list(range(1, 21))
    assert sorted(r.json()["task"]["key"] for r in responses) == sorted(
        f"API-{n}" for n in range(1, 21)
    )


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


async def test_creating_queues_a_task_created_delivery_for_subscribed_webhooks(
    db_client: AsyncClient,
) -> None:
    user = await register_and_login(db_client)
    team_id = await _create_team(db_client, user)
    project_id = await _create_project(db_client, user, team_id)
    await _subscribe(team_id, ["task.created"])

    r = await db_client.post(
        "/api/tasks.create", json={"project_id": project_id, "title": "Fix"}, headers=user.headers
    )

    task = r.json()["task"]
    [(event, payload)] = await _deliveries()
    assert event == "task.created"
    assert (payload["id"], payload["key"], payload["title"]) == (task["id"], "API-1", "Fix")


async def test_a_refused_create_queues_nothing(db_client: AsyncClient) -> None:
    user = await register_and_login(db_client)
    team_id = await _create_team(db_client, user)
    project_id = await _create_project(db_client, user, team_id)
    await _subscribe(team_id, ["task.created"])

    r = await db_client.post(
        "/api/tasks.create", json={"project_id": project_id, "title": ""}, headers=user.headers
    )

    assert r.status_code == 422
    assert await _deliveries() == []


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


async def test_create_is_audited_and_a_refused_create_leaves_no_entry(
    db_client: AsyncClient,
) -> None:
    user = await register_and_login(db_client)
    team_id = await _create_team(db_client, user)
    project_id = await _create_project(db_client, user, team_id)

    bad = await db_client.post(
        "/api/tasks.create", json={"project_id": project_id, "title": ""}, headers=user.headers
    )
    good = await db_client.post(
        "/api/tasks.create", json={"project_id": project_id, "title": "Fix"}, headers=user.headers
    )

    assert (bad.status_code, good.status_code) == (422, 200)
    [(action, actor, entity, changes)] = await _task_audit(team_id)
    assert (action, actor, entity) == ("task.created", str(user.id), good.json()["task"]["id"])
    assert changes["after"]["key"] == "API-1"  # type: ignore[index]
