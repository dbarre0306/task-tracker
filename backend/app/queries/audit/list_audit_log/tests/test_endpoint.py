import uuid

import pytest
from httpx import AsyncClient, Response

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_tasks")]


async def _create_org(c: AsyncClient, user: AuthedUser) -> str:
    r = await c.post(
        "/api/orgs.create", json={"name": "Acme", "slug": "acme"}, headers=user.headers
    )
    assert r.status_code == 200
    return str(r.json()["org"]["id"])


async def _create_task(c: AsyncClient, user: AuthedUser, org_id: str) -> str:
    r = await c.post(
        "/api/projects.create",
        json={"org_id": org_id, "name": "Public API", "key": "API"},
        headers=user.headers,
    )
    assert r.status_code == 200
    r = await c.post(
        "/api/tasks.create",
        json={"project_id": r.json()["project"]["id"], "title": "Fix login"},
        headers=user.headers,
    )
    assert r.status_code == 200
    return str(r.json()["task"]["id"])


async def _join(org_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(org_id), role)
        await commit_session(session)


async def _audit(c: AsyncClient, user: AuthedUser, **params: str | int) -> Response:
    return await c.get("/api/audit.list", params=params, headers=user.headers)


async def test_editing_a_title_shows_the_old_and_new_title_and_the_editor(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    task_id = await _create_task(db_client, owner, org_id)
    r = await db_client.post(
        "/api/tasks.update",
        json={"task_id": task_id, "version": 1, "title": "Fix the login page"},
        headers=owner.headers,
    )
    assert r.status_code == 200

    r = await _audit(db_client, owner, org_id=org_id, entity_type="task", limit=1)

    assert r.status_code == 200
    (entry,) = r.json()["entries"]
    assert (entry["action"], entry["entity_type"], entry["entity_id"]) == (
        "task.updated",
        "task",
        task_id,
    )
    assert entry["changes"] == {
        "key": "API-1",
        "before": {"title": "Fix login"},
        "after": {"title": "Fix the login page"},
    }
    assert entry["actor"] == {"id": str(owner.id), "full_name": "Al"}
    assert r.json()["response_metadata"]["next_cursor"] != ""  # task.created is older


async def test_owner_pages_through_the_whole_log(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    await _create_task(db_client, owner, org_id)  # org, project and task: three entries

    first = await _audit(db_client, owner, org_id=org_id, limit=2)
    cursor = first.json()["response_metadata"]["next_cursor"]
    second = await _audit(db_client, owner, org_id=org_id, limit=2, cursor=cursor)

    actions = [e["action"] for e in first.json()["entries"] + second.json()["entries"]]
    assert actions == ["task.created", "project.created", "org.created"]
    assert second.json()["response_metadata"]["next_cursor"] == ""


async def test_filters_by_actor(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    other = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)

    mine = await _audit(db_client, owner, org_id=org_id, actor_id=str(owner.id))
    theirs = await _audit(db_client, owner, org_id=org_id, actor_id=str(other.id))

    assert [e["action"] for e in mine.json()["entries"]] == ["org.created"]
    assert theirs.json()["entries"] == []


async def test_an_unknown_entity_type_is_422(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)

    r = await _audit(db_client, owner, org_id=org_id, entity_type="spaceship")

    assert r.status_code == 422


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_a_non_owner_is_refused(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    member = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    await _join(org_id, member, role)

    r = await _audit(db_client, member, org_id=org_id)

    assert r.status_code == 403


async def test_an_outsider_gets_404(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)

    r = await _audit(db_client, outsider, org_id=org_id)

    assert r.status_code == 404
