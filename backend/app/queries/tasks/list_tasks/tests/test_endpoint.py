import uuid

import pytest
from httpx import AsyncClient, Response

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
    r = await c.post(
        "/api/projects.create",
        json={"org_id": org_id, "name": f"Project {key}", "key": key},
        headers=user.headers,
    )
    assert r.status_code == 200
    return str(r.json()["project"]["id"])


async def _join(org_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(org_id), role)
        await commit_session(session)


async def _create_task(c: AsyncClient, user: AuthedUser, project_id: str, title: str) -> str:
    r = await c.post(
        "/api/tasks.create",
        json={"project_id": project_id, "title": title},
        headers=user.headers,
    )
    assert r.status_code == 200
    return str(r.json()["task"]["id"])


async def _list(c: AsyncClient, user: AuthedUser, project_id: str, **paging: str | int) -> Response:
    return await c.get(
        "/api/tasks.list", params={"project_id": project_id, **paging}, headers=user.headers
    )


@pytest.mark.parametrize("role", [Role.OWNER, Role.CONTRIBUTOR, Role.VIEWER])
async def test_every_member_lists_the_tasks_newest_first(
    db_client: AsyncClient, role: Role
) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    project_id = await _create_project(db_client, owner, org_id)
    other_project_id = await _create_project(db_client, owner, org_id, "WEB")
    ids = [await _create_task(db_client, owner, project_id, f"Task {i}") for i in range(1, 4)]
    await _create_task(db_client, owner, other_project_id, "Elsewhere")
    member = owner
    if role is not Role.OWNER:
        member = await register_and_login(db_client)
        await _join(org_id, member, role)

    r = await _list(db_client, member, project_id)

    assert r.status_code == 200
    tasks = r.json()["tasks"]
    assert [t["id"] for t in tasks] == ids[::-1]
    assert [t["key"] for t in tasks] == ["API-3", "API-2", "API-1"]
    assert [t["title"] for t in tasks] == ["Task 3", "Task 2", "Task 1"]


async def test_each_task_has_all_its_details(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    project_id = await _create_project(db_client, owner, org_id)
    created = await db_client.post(
        "/api/tasks.create",
        json={
            "project_id": project_id,
            "title": "Fix login",
            "description": "Users get a 500",
            "priority": "high",
            "assignee_id": str(owner.id),
            "due_date": "2027-01-31",
        },
        headers=owner.headers,
    )

    listed = (await _list(db_client, owner, project_id)).json()["tasks"]

    expected = {k: v for k, v in created.json()["task"].items() if k != "assignee_id"}
    assert listed == [{**expected, "assignee": {"id": str(owner.id), "name": "Al"}}]


async def test_list_names_the_assignee_for_a_viewer_without_exposing_emails(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    project_id = await _create_project(db_client, owner, org_id)
    viewer = await register_and_login(db_client)
    await _join(org_id, viewer, Role.VIEWER)
    for title, assignee in [("Assigned", str(owner.id)), ("Nobody", None)]:
        r = await db_client.post(
            "/api/tasks.create",
            json={"project_id": project_id, "title": title, "assignee_id": assignee},
            headers=owner.headers,
        )
        assert r.status_code == 200

    listed = (await _list(db_client, viewer, project_id)).json()["tasks"]

    by_title = {t["title"]: t for t in listed}
    assert by_title["Assigned"]["assignee"] == {"id": str(owner.id), "name": "Al"}
    assert by_title["Nobody"]["assignee"] is None
    assert all("email" not in t for t in listed)


async def test_project_without_tasks_lists_nothing(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    project_id = await _create_project(db_client, owner, await _create_org(db_client, owner))

    r = await _list(db_client, owner, project_id)

    assert r.json() == {"ok": True, "tasks": [], "response_metadata": {"next_cursor": ""}}


async def test_unknown_foreign_and_deleted_projects_are_the_same_not_found(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    project_id = await _create_project(db_client, owner, org_id)
    gone_id = await _create_project(db_client, owner, org_id, "OLD")
    deleted = await db_client.post(
        "/api/projects.delete", json={"org_id": org_id, "key": "OLD"}, headers=owner.headers
    )
    assert deleted.status_code == 200

    unknown = await _list(db_client, owner, str(uuid.uuid4()))
    foreign = await _list(db_client, outsider, project_id)
    gone = await _list(db_client, owner, gone_id)

    assert unknown.status_code == 404
    assert unknown.json()["error"] == "not_found"
    assert unknown.json() == foreign.json() == gone.json()


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.get("/api/tasks.list", params={"project_id": str(uuid.uuid4())})

    assert r.status_code == 401


async def test_pages_through_the_list_until_no_cursor_is_left(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    project_id = await _create_project(db_client, owner, await _create_org(db_client, owner))
    for i in range(1, 6):
        await _create_task(db_client, owner, project_id, f"Task {i}")

    keys: list[str] = []
    cursor = ""
    for _ in range(10):
        body = (await _list(db_client, owner, project_id, limit=2, cursor=cursor)).json()
        keys += [t["key"] for t in body["tasks"]]
        cursor = body["response_metadata"]["next_cursor"]
        if not cursor:
            break

    assert keys == ["API-5", "API-4", "API-3", "API-2", "API-1"]


async def test_exact_fit_last_page_has_no_cursor(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    project_id = await _create_project(db_client, owner, await _create_org(db_client, owner))
    for i in range(1, 3):
        await _create_task(db_client, owner, project_id, f"Task {i}")

    body = (await _list(db_client, owner, project_id, limit=2)).json()

    assert len(body["tasks"]) == 2
    assert body["response_metadata"] == {"next_cursor": ""}


@pytest.mark.parametrize("limit", [0, 101])
async def test_out_of_range_limit_is_422(db_client: AsyncClient, limit: int) -> None:
    owner = await register_and_login(db_client)

    r = await _list(db_client, owner, str(uuid.uuid4()), limit=limit)

    assert r.status_code == 422
    assert r.json()["error"] == "invalid_arguments"


@pytest.mark.parametrize("cursor", ["%%%garbage", "bm90LWpzb24", "WzFd", "WyI5OTk5OTk5OTk5OTk5Il0"])
async def test_bad_cursor_is_rejected(db_client: AsyncClient, cursor: str) -> None:
    owner = await register_and_login(db_client)
    project_id = await _create_project(db_client, owner, await _create_org(db_client, owner))

    r = await _list(db_client, owner, project_id, cursor=cursor)

    assert 400 <= r.status_code < 500
    assert r.json()["error"] == "invalid_cursor"


async def _delete(c: AsyncClient, user: AuthedUser, task_id: str) -> None:
    r = await c.post("/api/tasks.delete", json={"task_id": task_id}, headers=user.headers)
    assert r.status_code == 200


async def test_deleted_tasks_drop_out_of_the_list(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    project_id = await _create_project(db_client, owner, await _create_org(db_client, owner))
    ids = [await _create_task(db_client, owner, project_id, f"Task {i}") for i in range(1, 4)]

    await _delete(db_client, owner, ids[1])

    keys = [t["key"] for t in (await _list(db_client, owner, project_id)).json()["tasks"]]
    assert keys == ["API-3", "API-1"]


async def test_deleted_tasks_drop_out_of_the_pages_without_breaking_them(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    project_id = await _create_project(db_client, owner, await _create_org(db_client, owner))
    ids = [await _create_task(db_client, owner, project_id, f"Task {i}") for i in range(1, 6)]
    first = (await _list(db_client, owner, project_id, limit=2)).json()
    assert [t["key"] for t in first["tasks"]] == ["API-5", "API-4"]
    cursor = first["response_metadata"]["next_cursor"]

    # The task the next page starts with, and the one the cursor points at, both go away.
    await _delete(db_client, owner, ids[2])
    await _delete(db_client, owner, ids[3])

    second = (await _list(db_client, owner, project_id, limit=2, cursor=cursor)).json()
    assert [t["key"] for t in second["tasks"]] == ["API-2", "API-1"]
    assert second["response_metadata"] == {"next_cursor": ""}


async def test_a_project_whose_tasks_are_all_deleted_lists_nothing(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    project_id = await _create_project(db_client, owner, await _create_org(db_client, owner))
    await _delete(db_client, owner, await _create_task(db_client, owner, project_id, "Only"))

    r = await _list(db_client, owner, project_id)

    assert r.json() == {"ok": True, "tasks": [], "response_metadata": {"next_cursor": ""}}
