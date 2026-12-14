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


async def _create_task(c: AsyncClient, user: AuthedUser, team_id: str) -> str:
    project = await c.post(
        "/api/projects.create",
        json={"team_id": team_id, "name": "Public API", "key": "API"},
        headers=user.headers,
    )
    assert project.status_code == 200
    task = await c.post(
        "/api/tasks.create",
        json={"project_id": project.json()["project"]["id"], "title": "Fix"},
        headers=user.headers,
    )
    assert task.status_code == 200
    return str(task.json()["task"]["id"])


async def _comment(c: AsyncClient, user: AuthedUser, task_id: str, body: str) -> None:
    r = await c.post(
        "/api/comments.add", json={"task_id": task_id, "body": body}, headers=user.headers
    )
    assert r.status_code == 200


async def _list(
    c: AsyncClient, user: AuthedUser, task_id: str, limit: int | None = None
) -> Response:
    params: dict[str, str | int] = {"task_id": task_id}
    if limit is not None:
        params["limit"] = limit
    return await c.get("/api/comments.list", params=params, headers=user.headers)


async def test_a_viewer_reads_the_thread_oldest_first_with_authors(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    viewer = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    task_id = await _create_task(db_client, owner, team_id)
    async with get_sessionmaker()() as session:
        await insert_membership(session, viewer.id, uuid.UUID(team_id), Role.VIEWER)
        await commit_session(session)
    await _comment(db_client, owner, task_id, "first")
    await _comment(db_client, viewer, task_id, "second")

    r = await _list(db_client, viewer, task_id)

    assert r.status_code == 200
    body = r.json()
    assert [(c["body"], c["author"]["id"]) for c in body["comments"]] == [
        ("first", str(owner.id)),
        ("second", str(viewer.id)),
    ]
    assert body["comments"][0]["author"]["name"]
    assert body["comments"][0]["task_id"] == task_id
    assert body["has_more"] is False


async def test_limit_sends_the_latest_and_says_more_exist(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    task_id = await _create_task(db_client, owner, await _create_team(db_client, owner))
    for body in ("one", "two", "three"):
        await _comment(db_client, owner, task_id, body)

    r = await _list(db_client, owner, task_id, limit=2)

    assert [c["body"] for c in r.json()["comments"]] == ["two", "three"]
    assert r.json()["has_more"] is True


@pytest.mark.parametrize("limit", [0, 501])
async def test_limit_out_of_range_is_422(db_client: AsyncClient, limit: int) -> None:
    owner = await register_and_login(db_client)

    r = await _list(db_client, owner, str(uuid.uuid4()), limit=limit)

    assert r.status_code == 422


async def test_unknown_foreign_and_deleted_tasks_are_the_same_not_found(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    task_id = await _create_task(db_client, owner, await _create_team(db_client, owner))

    unknown = await _list(db_client, owner, str(uuid.uuid4()))
    foreign = await _list(db_client, outsider, task_id)
    deleted = await db_client.post(
        "/api/tasks.delete", json={"task_id": task_id}, headers=owner.headers
    )
    assert deleted.status_code == 200
    of_deleted = await _list(db_client, owner, task_id)

    assert unknown.status_code == 404
    assert unknown.json() == foreign.json() == of_deleted.json()


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.get("/api/comments.list", params={"task_id": str(uuid.uuid4())})

    assert r.status_code == 401


async def test_post_is_not_allowed(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)

    r = await db_client.post(
        "/api/comments.list", json={"task_id": str(uuid.uuid4())}, headers=owner.headers
    )

    assert r.status_code == 405
