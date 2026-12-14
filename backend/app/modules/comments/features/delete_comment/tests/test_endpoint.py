import uuid

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_comments")]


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


async def _join(team_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(team_id), role)
        await commit_session(session)


async def _comment(c: AsyncClient, user: AuthedUser, task_id: str, body: str = "Hi") -> str:
    r = await c.post(
        "/api/comments.add", json={"task_id": task_id, "body": body}, headers=user.headers
    )
    assert r.status_code == 200
    return str(r.json()["comment"]["id"])


async def _delete(c: AsyncClient, user: AuthedUser, comment_id: str) -> Response:
    return await c.post(
        "/api/comments.delete", json={"comment_id": comment_id}, headers=user.headers
    )


async def _thread(c: AsyncClient, user: AuthedUser, task_id: str) -> list[str]:
    r = await c.get("/api/comments.list", params={"task_id": task_id}, headers=user.headers)
    return [c["body"] for c in r.json()["comments"]]


async def _setup(c: AsyncClient) -> tuple[AuthedUser, str, str]:
    owner = await register_and_login(c)
    team_id = await _create_team(c, owner)
    return owner, team_id, await _create_task(c, owner, team_id)


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_a_member_deletes_their_own_comment_which_is_hidden_not_erased(
    db_client: AsyncClient, role: Role
) -> None:
    owner, team_id, task_id = await _setup(db_client)
    member = await register_and_login(db_client)
    await _join(team_id, member, role)
    mine = await _comment(db_client, member, task_id, "mine")
    await _comment(db_client, owner, task_id, "kept")

    r = await _delete(db_client, member, mine)

    assert r.status_code == 200
    assert r.json() == {"ok": True}
    assert await _thread(db_client, owner, task_id) == ["kept"]
    async with get_sessionmaker()() as session:
        hidden = await session.scalar(
            text("SELECT deleted_at IS NOT NULL FROM comments WHERE id = :id"), {"id": mine}
        )
    assert hidden is True


async def test_an_owner_deletes_someone_elses_comment(db_client: AsyncClient) -> None:
    owner, team_id, task_id = await _setup(db_client)
    member = await register_and_login(db_client)
    await _join(team_id, member, Role.CONTRIBUTOR)
    theirs = await _comment(db_client, member, task_id)

    r = await _delete(db_client, owner, theirs)

    assert r.status_code == 200
    assert await _thread(db_client, owner, task_id) == []


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_a_non_owner_cannot_delete_someone_elses_comment(
    db_client: AsyncClient, role: Role
) -> None:
    owner, team_id, task_id = await _setup(db_client)
    member = await register_and_login(db_client)
    await _join(team_id, member, role)
    owners = await _comment(db_client, owner, task_id, "the owner's")

    r = await _delete(db_client, member, owners)

    assert r.status_code == 403
    assert r.json()["error"] == "permission_denied"
    assert await _thread(db_client, owner, task_id) == ["the owner's"]


async def test_unknown_foreign_and_already_deleted_are_the_same_not_found(
    db_client: AsyncClient,
) -> None:
    owner, _, task_id = await _setup(db_client)
    outsider = await register_and_login(db_client)
    comment_id = await _comment(db_client, owner, task_id)

    unknown = await _delete(db_client, owner, str(uuid.uuid4()))
    foreign = await _delete(db_client, outsider, comment_id)
    first = await _delete(db_client, owner, comment_id)
    again = await _delete(db_client, owner, comment_id)

    assert first.status_code == 200
    assert unknown.status_code == 404
    assert unknown.json() == foreign.json() == again.json()


async def test_a_comment_on_a_deleted_task_is_not_found(db_client: AsyncClient) -> None:
    owner, _, task_id = await _setup(db_client)
    comment_id = await _comment(db_client, owner, task_id)
    gone = await db_client.post(
        "/api/tasks.delete", json={"task_id": task_id}, headers=owner.headers
    )
    assert gone.status_code == 200

    r = await _delete(db_client, owner, comment_id)

    assert r.status_code == 404


async def test_requires_auth(db_client: AsyncClient) -> None:
    r = await db_client.post("/api/comments.delete", json={"comment_id": str(uuid.uuid4())})

    assert r.status_code == 401


async def test_deleting_is_audited_and_refusals_leave_no_entry(db_client: AsyncClient) -> None:
    owner, team_id, task_id = await _setup(db_client)
    viewer = await register_and_login(db_client)
    await _join(team_id, viewer, Role.VIEWER)
    comment_id = await _comment(db_client, owner, task_id, "Looks good")

    refused = await _delete(db_client, viewer, comment_id)
    deleted = await _delete(db_client, owner, comment_id)

    assert (refused.status_code, deleted.status_code) == (403, 200)
    async with get_sessionmaker()() as session:
        rows = (
            await session.execute(
                text(
                    "SELECT action, actor_id, changes FROM audit_log"
                    " WHERE entity_type = 'comment' AND action = 'comment.deleted'"
                )
            )
        ).all()
    assert [(a, str(actor), ch) for a, actor, ch in rows] == [
        (
            "comment.deleted",
            str(owner.id),
            {"before": {"task": "API-1", "author_id": str(owner.id), "body": "Looks good"}},
        )
    ]
