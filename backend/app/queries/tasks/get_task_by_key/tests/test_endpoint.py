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


async def _create_task(c: AsyncClient, user: AuthedUser, project_id: str) -> dict[str, object]:
    r = await c.post(
        "/api/tasks.create",
        json={"project_id": project_id, "title": "Fix login"},
        headers=user.headers,
    )
    assert r.status_code == 200
    task: dict[str, object] = r.json()["task"]
    return task


def _as_detail(created: dict[str, object], assignee: dict[str, str] | None) -> dict[str, object]:
    """What `tasks.create` returned, as `tasks.getByKey` shows it: the assignee grouped, no tags."""
    fields = {k: v for k, v in created.items() if k != "assignee_id"}
    return {**fields, "assignee": assignee, "tags": []}


async def _by_key(c: AsyncClient, user: AuthedUser, org_id: str, key: str) -> Response:
    return await c.get(
        "/api/tasks.getByKey", params={"org_id": org_id, "key": key}, headers=user.headers
    )


@pytest.mark.parametrize("role", [Role.OWNER, Role.CONTRIBUTOR, Role.VIEWER])
async def test_every_member_finds_a_task_by_its_key(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    project_id = await _create_project(db_client, owner, org_id)
    await _create_task(db_client, owner, project_id)
    second = await _create_task(db_client, owner, project_id)
    member = owner
    if role is not Role.OWNER:
        member = await register_and_login(db_client)
        await _join(org_id, member, role)

    r = await _by_key(db_client, member, org_id, "API-2")

    assert r.status_code == 200
    assert r.json() == {"ok": True, "task": _as_detail(second, None)}
    assert second["key"] == "API-2"


async def test_the_same_key_in_two_orgs_finds_each_orgs_own_task(db_client: AsyncClient) -> None:
    alice = await register_and_login(db_client)
    bob = await register_and_login(db_client)
    alice_org = await _create_org(db_client, alice, "alice")
    bob_org = await _create_org(db_client, bob, "bob")
    alices = await _create_task(
        db_client, alice, await _create_project(db_client, alice, alice_org)
    )
    bobs = await _create_task(db_client, bob, await _create_project(db_client, bob, bob_org))

    found_alices = await _by_key(db_client, alice, alice_org, "API-1")
    found_bobs = await _by_key(db_client, bob, bob_org, "API-1")

    assert found_alices.json()["task"]["id"] == alices["id"]
    assert found_bobs.json()["task"]["id"] == bobs["id"]


@pytest.mark.parametrize("key", ["API-8", "WEB-1", "api-1", "API-0", "API-1x", "API", "", "-1"])
async def test_unknown_or_malformed_key_is_not_found(db_client: AsyncClient, key: str) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    await _create_task(db_client, owner, await _create_project(db_client, owner, org_id))

    r = await _by_key(db_client, owner, org_id, key)

    assert r.status_code == 404
    assert r.json()["error"] == "not_found"


async def test_task_of_a_deleted_project_is_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    await _create_task(db_client, owner, await _create_project(db_client, owner, org_id))
    deleted = await db_client.post(
        "/api/projects.delete", json={"org_id": org_id, "key": "API"}, headers=owner.headers
    )
    assert deleted.status_code == 200

    r = await _by_key(db_client, owner, org_id, "API-1")

    assert r.status_code == 404


async def test_non_member_cannot_tell_a_real_key_from_a_made_up_one(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    await _create_task(db_client, owner, await _create_project(db_client, owner, org_id))

    real = await _by_key(db_client, outsider, org_id, "API-1")
    made_up = await _by_key(db_client, outsider, org_id, "API-99")
    no_org = await _by_key(db_client, outsider, str(uuid.uuid4()), "API-1")

    assert real.status_code == 404
    assert real.json() == made_up.json() == no_org.json()


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.get(
        "/api/tasks.getByKey", params={"org_id": str(uuid.uuid4()), "key": "API-1"}
    )

    assert r.status_code == 401


async def test_deleted_task_is_not_found_by_its_key_and_the_next_one_still_is_found(
    db_client: AsyncClient,
) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    project_id = await _create_project(db_client, owner, org_id)
    doomed = await _create_task(db_client, owner, project_id)
    kept = await _create_task(db_client, owner, project_id)
    assert (await _by_key(db_client, owner, org_id, "API-1")).status_code == 200
    deleted = await db_client.post(
        "/api/tasks.delete", json={"task_id": doomed["id"]}, headers=owner.headers
    )
    assert deleted.status_code == 200

    gone = await _by_key(db_client, owner, org_id, "API-1")
    next_one = await _by_key(db_client, owner, org_id, "API-2")

    assert gone.status_code == 404
    assert gone.json()["error"] == "not_found"
    assert next_one.json()["task"] == _as_detail(kept, None)


async def test_the_assignee_is_returned_with_their_name(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    org_id = await _create_org(db_client, owner)
    project_id = await _create_project(db_client, owner, org_id)
    created = await db_client.post(
        "/api/tasks.create",
        json={"project_id": project_id, "title": "Fix login", "assignee_id": str(owner.id)},
        headers=owner.headers,
    )
    assert created.status_code == 200

    r = await _by_key(db_client, owner, org_id, "API-1")

    assert r.json()["task"]["assignee"] == {"id": str(owner.id), "name": "Al"}
    assert "assignee_id" not in r.json()["task"]
