import uuid

import pytest
from httpx import AsyncClient, Response

from app.persistence.session import commit_session, get_sessionmaker
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership, insert_tag
from tests.helpers.http import AuthedUser, register_and_login

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_tags")]


async def _create_team(c: AsyncClient, user: AuthedUser, slug: str = "acme") -> str:
    r = await c.post("/api/teams.create", json={"name": "Acme", "slug": slug}, headers=user.headers)
    assert r.status_code == 200
    return str(r.json()["team"]["id"])


async def _join(team_id: str, user: AuthedUser, role: Role) -> None:
    async with get_sessionmaker()() as session:
        await insert_membership(session, user.id, uuid.UUID(team_id), role)
        await commit_session(session)


async def _tags(team_id: str, *tags: tuple[str, bool]) -> None:
    async with get_sessionmaker()() as session:
        for name, is_active in tags:
            await insert_tag(session, uuid.UUID(team_id), name, is_active=is_active)
        await commit_session(session)


async def _list(c: AsyncClient, user: AuthedUser, team_id: str, **params: str | int) -> Response:
    return await c.get(
        "/api/tags.list", params={"team_id": team_id, **params}, headers=user.headers
    )


def _names(r: Response) -> list[str]:
    return [t["name"] for t in r.json()["tags"]]


@pytest.mark.parametrize("role", [Role.OWNER, Role.CONTRIBUTOR, Role.VIEWER])
async def test_every_member_lists_the_tags_by_name(db_client: AsyncClient, role: Role) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _tags(team_id, ("chore", True), ("Bug", True), ("Old", False))
    member = owner
    if role is not Role.OWNER:
        member = await register_and_login(db_client)
        await _join(team_id, member, role)

    r = await _list(db_client, member, team_id)

    assert r.status_code == 200
    assert _names(r) == ["Bug", "chore", "Old"]
    assert r.json()["has_more"] is False
    bug = r.json()["tags"][0]
    assert set(bug) == {"id", "team_id", "name", "color", "is_active", "task_count"}
    assert (bug["team_id"], bug["color"], bug["is_active"]) == (team_id, "red", True)


async def test_search_state_sort_and_limit(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)
    await _tags(team_id, ("Bugfix", True), ("Debug", False), ("Chore", True), ("Old", False))

    searched = await _list(db_client, owner, team_id, search=" bug ")
    inactive = await _list(db_client, owner, team_id, active="inactive")
    by_state = await _list(db_client, owner, team_id, sort="active", dir="desc")
    first = await _list(db_client, owner, team_id, limit=1)

    assert _names(searched) == ["Bugfix", "Debug"]
    assert _names(inactive) == ["Debug", "Old"]
    assert _names(by_state) == ["Debug", "Old", "Bugfix", "Chore"]
    assert (_names(first), first.json()["has_more"]) == (["Bugfix"], True)


async def test_non_member_gets_not_found(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    outsider = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    foreign = await _list(db_client, outsider, team_id)
    unknown = await _list(db_client, outsider, str(uuid.uuid4()))

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.json() == unknown.json()


@pytest.mark.parametrize(
    "params",
    [{"active": "deleted"}, {"sort": "color"}, {"dir": "up"}, {"limit": 0}, {"limit": 101}],
)
async def test_bad_arguments_are_422(db_client: AsyncClient, params: dict[str, str | int]) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await _list(db_client, owner, team_id, **params)

    assert r.status_code == 422


async def test_is_a_get_only(db_client: AsyncClient) -> None:
    owner = await register_and_login(db_client)
    team_id = await _create_team(db_client, owner)

    r = await db_client.post("/api/tags.list", json={"team_id": team_id}, headers=owner.headers)

    assert r.status_code == 405
