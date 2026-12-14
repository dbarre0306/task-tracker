import uuid

import pytest
from httpx import AsyncClient, Response

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_tasks")]


async def _create_team(c: AsyncClient, user: AuthedUser, slug: str = "acme") -> str:
    r = await c.post("/api/teams.create", json={"name": "Acme", "slug": slug}, headers=user.headers)
    assert r.status_code == 200
    return str(r.json()["team"]["id"])


async def _create_project(c: AsyncClient, user: AuthedUser, team_id: str, key: str = "API") -> str:
    r = await c.post(
        "/api/projects.create",
        json={"team_id": team_id, "name": f"Project {key}", "key": key},
        headers=user.headers,
    )
    assert r.status_code == 200
    return str(r.json()["project"]["id"])


async def _join(team_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(team_id), role)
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
    team_id = await _create_team(db_client, owner)
    project_id = await _create_project(db_client, owner, team_id)
    other_project_id = await _create_project(db_client, owner, team_id, "WEB")
    ids = [await _create_task(db_client, owner, project_id, f"Task {i}") for i in range(1, 4)]
    await _create_task(db_client, owner, other_project_id, "Elsewhere")
    member = owner
    if role is not Role.OWNER:
        member = await register_and_login(db_client)
        await _join(team_id, member, role)

    r = await _list(db_client, member, project_id)

    assert r.status_code == 200
    tasks = r.json()["tasks"]
    assert [t["id"] for t in tasks] == ids[::-1]
    assert [t["key"] for t in tasks] == ["API-3", "API-2", "API-1"]
    assert [t["title"] for t in tasks] == ["Task 3", "Task 2", "Task 1"]


async def test_each_task_has_all_its_details(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    project_id = await _create_project(db_client, owner, team_id)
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

    # The list leaves out the version: only an edit, made from the opened task, needs it.
    hidden = {"assignee_id", "version"}
    expected = {k: v for k, v in created.json()["task"].items() if k not in hidden}
    assignee = {"id": str(owner.id), "name": "Al"}
    assert listed == [{**expected, "assignee": assignee, "deleted_at": None, "tags": []}]


async def test_list_names_the_assignee_for_a_viewer_without_exposing_emails(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    project_id = await _create_project(db_client, owner, team_id)
    viewer = await register_and_login(db_client)
    await _join(team_id, viewer, Role.VIEWER)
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
    project_id = await _create_project(db_client, owner, await _create_team(db_client, owner))

    r = await _list(db_client, owner, project_id)

    assert r.json() == {"ok": True, "tasks": [], "has_more": False}


async def test_unknown_foreign_and_deleted_projects_are_the_same_not_found(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    project_id = await _create_project(db_client, owner, team_id)
    gone_id = await _create_project(db_client, owner, team_id, "OLD")
    deleted = await db_client.post(
        "/api/projects.delete", json={"team_id": team_id, "key": "OLD"}, headers=owner.headers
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


async def test_limit_returns_the_first_tasks_and_says_whether_more_follow(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    project_id = await _create_project(db_client, owner, await _create_team(db_client, owner))
    for i in range(1, 4):
        await _create_task(db_client, owner, project_id, f"Task {i}")

    first = (await _list(db_client, owner, project_id, limit=2)).json()
    exact = (await _list(db_client, owner, project_id, limit=3)).json()

    assert [t["key"] for t in first["tasks"]] == ["API-3", "API-2"]
    assert first["has_more"] is True
    assert len(exact["tasks"]) == 3
    assert exact["has_more"] is False


async def test_sorts_by_the_asked_column_and_direction(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    project_id = await _create_project(db_client, owner, await _create_team(db_client, owner))
    for title in ["b", "c", "a"]:
        await _create_task(db_client, owner, project_id, title)

    asc = await _list(db_client, owner, project_id, sort="title", dir="asc")
    desc = await _list(db_client, owner, project_id, sort="title", dir="desc")

    assert [t["title"] for t in asc.json()["tasks"]] == ["a", "b", "c"]
    assert [t["title"] for t in desc.json()["tasks"]] == ["c", "b", "a"]


async def test_filters_by_status_priority_assignee_and_search(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    project_id = await _create_project(db_client, owner, await _create_team(db_client, owner))
    for title, priority, assignee in [
        ("Fix login", "high", str(owner.id)),
        ("Write docs", "high", None),
        ("Login styles", "low", None),
    ]:
        r = await db_client.post(
            "/api/tasks.create",
            json={
                "project_id": project_id,
                "title": title,
                "priority": priority,
                "assignee_id": assignee,
            },
            headers=owner.headers,
        )
        assert r.status_code == 200

    async def keys(**params: str) -> list[str]:
        body = (await _list(db_client, owner, project_id, **params)).json()
        return [t["key"] for t in body["tasks"]]

    assert await keys(priority="high") == ["API-2", "API-1"]
    assert await keys(status="todo", priority="low") == ["API-3"]
    assert await keys(status="done") == []
    assert await keys(assignee=str(owner.id)) == ["API-1"]
    assert await keys(assignee="unassigned") == ["API-3", "API-2"]
    assert await keys(search="  LOGIN ") == ["API-3", "API-1"]
    assert await keys(search="api-2") == ["API-2"]
    assert await keys(search="login", priority="high", assignee=str(owner.id)) == ["API-1"]
    assert await keys(search="") == ["API-3", "API-2", "API-1"]


@pytest.mark.parametrize(
    "params",
    [
        {"sort": "description"},
        {"dir": "up"},
        {"cursor": "abc"},
        {"status": "open"},
        {"priority": "critical"},
        {"assignee": "nobody"},
        {"search": "x" * 201},
    ],
)
async def test_unknown_filter_sort_direction_or_argument_is_422(
    db_client: AsyncClient, params: dict[str, str]
) -> None:
    owner = await register_and_login(db_client)

    r = await _list(db_client, owner, str(uuid.uuid4()), **params)

    assert r.status_code == 422
    assert r.json()["error"] == "invalid_arguments"


@pytest.mark.parametrize("limit", [0, 101])
async def test_out_of_range_limit_is_422(db_client: AsyncClient, limit: int) -> None:
    owner = await register_and_login(db_client)

    r = await _list(db_client, owner, str(uuid.uuid4()), limit=limit)

    assert r.status_code == 422
    assert r.json()["error"] == "invalid_arguments"


async def _delete(c: AsyncClient, user: AuthedUser, task_id: str) -> None:
    r = await c.post("/api/tasks.delete", json={"task_id": task_id}, headers=user.headers)
    assert r.status_code == 200


async def test_deleted_tasks_drop_out_of_the_list(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    project_id = await _create_project(db_client, owner, await _create_team(db_client, owner))
    ids = [await _create_task(db_client, owner, project_id, f"Task {i}") for i in range(1, 4)]

    await _delete(db_client, owner, ids[1])

    keys = [t["key"] for t in (await _list(db_client, owner, project_id)).json()["tasks"]]
    assert keys == ["API-3", "API-1"]


async def test_a_project_whose_tasks_are_all_deleted_lists_nothing(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    project_id = await _create_project(db_client, owner, await _create_team(db_client, owner))
    await _delete(db_client, owner, await _create_task(db_client, owner, project_id, "Only"))

    r = await _list(db_client, owner, project_id)

    assert r.json() == {"ok": True, "tasks": [], "has_more": False}


async def test_an_owner_can_list_only_the_deleted_tasks(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    project_id = await _create_project(db_client, owner, await _create_team(db_client, owner))
    ids = [await _create_task(db_client, owner, project_id, f"Task {i}") for i in range(1, 4)]
    await _delete(db_client, owner, ids[1])

    r = await _list(db_client, owner, project_id, deleted="true")

    assert r.status_code == 200
    listed = r.json()["tasks"]
    assert [t["key"] for t in listed] == ["API-2"]
    assert listed[0]["deleted_at"] is not None
    live = (await _list(db_client, owner, project_id)).json()["tasks"]
    assert [t["key"] for t in live] == ["API-3", "API-1"]


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_contributors_and_viewers_may_not_list_deleted_tasks(
    db_client: AsyncClient, role: Role
) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    project_id = await _create_project(db_client, owner, team_id)
    member = await register_and_login(db_client)
    await _join(team_id, member, role)

    r = await _list(db_client, member, project_id, deleted="true")

    assert r.status_code == 403
    assert r.json()["error"] == "permission_denied"


async def test_a_deleted_task_cannot_be_deleted_again(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    project_id = await _create_project(db_client, owner, await _create_team(db_client, owner))
    task_id = await _create_task(db_client, owner, project_id, "Gone")
    await _delete(db_client, owner, task_id)

    r = await db_client.post("/api/tasks.delete", json={"task_id": task_id}, headers=owner.headers)

    assert r.status_code == 404


async def _tag(c: AsyncClient, user: AuthedUser, team_id: str, name: str) -> str:
    r = await c.post(
        "/api/tags.create",
        json={"team_id": team_id, "name": name, "color": "red"},
        headers=user.headers,
    )
    return str(r.json()["tag"]["id"])


async def test_filtering_by_two_tags_shows_tasks_with_either(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    project_id = await _create_project(db_client, owner, team_id)
    bug, ui, docs = [await _tag(db_client, owner, team_id, n) for n in ("Bug", "UI", "Docs")]
    tagged = {
        "Crash": [bug],
        "Layout": [ui],
        "Both": [bug, ui],
        "Readme": [docs],
        "Plain": [],
    }
    for title, tag_ids in tagged.items():
        task_id = await _create_task(db_client, owner, project_id, title)
        r = await db_client.post(
            "/api/tasks.setTags",
            json={"task_id": task_id, "tag_ids": tag_ids},
            headers=owner.headers,
        )
        assert r.status_code == 200

    r = await db_client.get(
        "/api/tasks.list",
        params=[
            ("project_id", project_id),
            ("tags", bug),
            ("tags", ui),
            ("sort", "title"),
            ("dir", "asc"),
        ],
        headers=owner.headers,
    )

    assert r.status_code == 200
    assert [t["title"] for t in r.json()["tasks"]] == ["Both", "Crash", "Layout"]


@pytest.mark.parametrize("tags", [["not-a-uuid"], [str(uuid.uuid4()) for _ in range(51)]])
async def test_a_bad_tags_filter_is_422(db_client: AsyncClient, tags: list[str]) -> None:
    owner = await register_and_login(db_client)
    project_id = await _create_project(db_client, owner, await _create_team(db_client, owner))

    r = await db_client.get(
        "/api/tasks.list",
        params=[("project_id", project_id), *(("tags", t) for t in tags)],
        headers=owner.headers,
    )

    assert r.status_code == 422
