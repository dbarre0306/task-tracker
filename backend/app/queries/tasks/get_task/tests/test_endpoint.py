import uuid

import pytest
from httpx import AsyncClient, Response

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership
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
    c: AsyncClient, user: AuthedUser, project_id: str, **optional: object
) -> str:
    r = await c.post(
        "/api/tasks.create",
        json={"project_id": project_id, "title": "Fix login", **optional},
        headers=user.headers,
    )
    assert r.status_code == 200
    return str(r.json()["task"]["id"])


async def _get(c: AsyncClient, user: AuthedUser, task_id: str) -> Response:
    return await c.get("/api/tasks.get", params={"task_id": task_id}, headers=user.headers)


@pytest.mark.parametrize("role", [Role.OWNER, Role.CONTRIBUTOR, Role.VIEWER])
async def test_every_member_opens_a_task_with_all_its_details(
    db_client: AsyncClient, role: Role
) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    project_id = await _create_project(db_client, owner, team_id)
    task_id = await _create_task(
        db_client,
        owner,
        project_id,
        description="Users get a 500",
        priority="urgent",
        assignee_id=str(owner.id),
        due_date="2027-01-31",
    )
    member = owner
    if role is not Role.OWNER:
        member = await register_and_login(db_client)
        await _join(team_id, member, role)

    r = await _get(db_client, member, task_id)

    assert r.status_code == 200
    assert r.json() == {
        "ok": True,
        "task": {
            "id": task_id,
            "project_id": project_id,
            "number": 1,
            "key": "API-1",
            "title": "Fix login",
            "description": "Users get a 500",
            "status": "todo",
            "priority": "urgent",
            "reporter_id": str(owner.id),
            "assignee": {"id": str(owner.id), "name": "Al"},
            "due_date": "2027-01-31",
            "version": 1,
            "tags": [],
        },
    }


async def test_an_unassigned_task_has_no_assignee(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    task_id = await _create_task(db_client, owner, await _create_project(db_client, owner, team_id))

    r = await _get(db_client, owner, task_id)

    assert r.json()["task"]["assignee"] is None


async def test_unknown_task_is_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)

    r = await _get(db_client, owner, str(uuid.uuid4()))

    assert r.status_code == 404
    assert r.json()["error"] == "not_found"


async def test_task_of_another_team_is_the_same_not_found_as_an_unknown_one(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    task_id = await _create_task(db_client, owner, await _create_project(db_client, owner, team_id))

    foreign = await _get(db_client, outsider, task_id)
    unknown = await _get(db_client, outsider, str(uuid.uuid4()))

    assert foreign.status_code == 404
    assert foreign.json() == unknown.json()


async def test_task_of_a_deleted_project_is_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    task_id = await _create_task(db_client, owner, await _create_project(db_client, owner, team_id))
    deleted = await db_client.post(
        "/api/projects.delete", json={"team_id": team_id, "key": "API"}, headers=owner.headers
    )
    assert deleted.status_code == 200

    r = await _get(db_client, owner, task_id)

    assert r.status_code == 404


async def test_malformed_id_is_422(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)

    r = await _get(db_client, owner, "not-a-uuid")

    assert r.status_code == 422
    assert r.json()["error"] == "invalid_arguments"
    assert [f["field"] for f in r.json()["details"]["fields"]] == ["query.task_id"]


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.get("/api/tasks.get", params={"task_id": str(uuid.uuid4())})

    assert r.status_code == 401


async def test_post_is_not_allowed(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)

    r = await db_client.post(
        "/api/tasks.get", json={"task_id": str(uuid.uuid4())}, headers=owner.headers
    )

    assert r.status_code == 405


async def test_deleted_task_is_not_found_and_so_is_one_that_never_existed(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    task_id = await _create_task(db_client, owner, await _create_project(db_client, owner, team_id))
    assert (await _get(db_client, owner, task_id)).status_code == 200
    deleted = await db_client.post(
        "/api/tasks.delete", json={"task_id": task_id}, headers=owner.headers
    )
    assert deleted.status_code == 200

    gone = await _get(db_client, owner, task_id)
    never = await _get(db_client, owner, str(uuid.uuid4()))

    assert gone.status_code == 404
    assert gone.json() == never.json()


async def test_shows_the_tags_set_on_the_task(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    task_id = await _create_task(db_client, owner, await _create_project(db_client, owner, team_id))
    created = [
        (
            await db_client.post(
                "/api/tags.create",
                json={"team_id": team_id, "name": name, "color": color},
                headers=owner.headers,
            )
        ).json()["tag"]
        for name, color in (("UI", "blue"), ("Bug", "red"))
    ]
    await db_client.post(
        "/api/tasks.setTags",
        json={"task_id": task_id, "tag_ids": [t["id"] for t in created]},
        headers=owner.headers,
    )

    r = await _get(db_client, owner, task_id)

    ui, bug = created
    assert r.json()["task"]["tags"] == [
        {"id": bug["id"], "name": "Bug", "color": "red", "is_active": True},
        {"id": ui["id"], "name": "UI", "color": "blue", "is_active": True},
    ]
