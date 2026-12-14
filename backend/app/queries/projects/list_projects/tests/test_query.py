import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.persistence.tables import projects
from app.queries.projects.list_projects.model import ProjectListItem, ProjectSort, SortDirection
from app.queries.projects.list_projects.query import SqlProjectListQuery
from tests.helpers.db import insert_project, insert_team

pytestmark = pytest.mark.db


async def _team_with(session: AsyncSession, *projects_: tuple[str, str]) -> uuid.UUID:
    """A team with the given (key, name) projects, added out of order in one transaction."""
    team = await insert_team(session)
    for key, name in projects_:
        await insert_project(session, team.id, key, name)
    return team.id


async def _keys(
    session: AsyncSession,
    team_id: uuid.UUID,
    *,
    text: str = "",
    sort: ProjectSort = ProjectSort.KEY,
    direction: SortDirection = SortDirection.ASC,
    limit: int = 25,
) -> tuple[list[str], bool]:
    items, has_more = await SqlProjectListQuery(session).list_for_team(
        team_id, text=text, sort=sort, direction=direction, limit=limit
    )
    return [i.key for i in items], has_more


async def test_lists_the_teams_projects_alphabetically_by_key(db_session: AsyncSession) -> None:
    team_id = await _team_with(db_session, ("WEB", "Web"), ("API", "Api"), ("OPS", "Ops"))
    elsewhere = await _team_with(db_session, ("ZZ", "Zz"))

    assert await _keys(db_session, team_id) == (["API", "OPS", "WEB"], False)
    assert await _keys(db_session, elsewhere) == (["ZZ"], False)
    assert await _keys(db_session, uuid.uuid4()) == ([], False)


async def test_each_item_has_the_id_team_key_and_name(db_session: AsyncSession) -> None:
    team = await insert_team(db_session)
    project = await insert_project(db_session, team.id, "API", "Public API")

    items, _ = await SqlProjectListQuery(db_session).list_for_team(
        team.id, text="", sort=ProjectSort.KEY, direction=SortDirection.ASC, limit=25
    )

    assert items == [ProjectListItem(project.id, team.id, "API", "Public API")]


async def test_sorts_by_key_descending(db_session: AsyncSession) -> None:
    team_id = await _team_with(db_session, ("BB", "b"), ("AA", "a"), ("CC", "c"))

    keys, _ = await _keys(db_session, team_id, direction=SortDirection.DESC)

    assert keys == ["CC", "BB", "AA"]


@pytest.mark.parametrize(
    ("direction", "expected"),
    [
        (SortDirection.ASC, ["ZED", "AA", "MM", "BB"]),
        (SortDirection.DESC, ["BB", "AA", "MM", "ZED"]),
    ],
)
async def test_sorts_by_name_ignoring_case_with_ties_broken_by_key(
    db_session: AsyncSession, direction: SortDirection, expected: list[str]
) -> None:
    team_id = await _team_with(
        db_session, ("BB", "zebra"), ("MM", "Mango"), ("AA", "mango"), ("ZED", "apple")
    )

    keys, _ = await _keys(db_session, team_id, sort=ProjectSort.NAME, direction=direction)

    assert keys == expected


async def test_search_matches_key_or_name_ignoring_case(db_session: AsyncSession) -> None:
    team_id = await _team_with(
        db_session, ("API", "Public interface"), ("WEB", "Website"), ("OPS", "Operations")
    )

    assert await _keys(db_session, team_id, text="ap") == (["API"], False)
    assert await _keys(db_session, team_id, text="SITE") == (["WEB"], False)
    assert await _keys(db_session, team_id, text="p") == (["API", "OPS"], False)
    assert await _keys(db_session, team_id, text="nothing") == ([], False)


async def test_search_treats_wildcards_literally(db_session: AsyncSession) -> None:
    team_id = await _team_with(db_session, ("AA", "100% done"), ("BB", "a_b"), ("CC", "plain"))

    assert await _keys(db_session, team_id, text="%") == (["AA"], False)
    assert await _keys(db_session, team_id, text="_") == (["BB"], False)


async def test_limit_cuts_the_list_and_says_more_follow(db_session: AsyncSession) -> None:
    team_id = await _team_with(db_session, ("CC", "c"), ("AA", "a"), ("BB", "b"))

    assert await _keys(db_session, team_id, limit=2) == (["AA", "BB"], True)
    assert await _keys(db_session, team_id, limit=3) == (["AA", "BB", "CC"], False)


async def test_deleted_projects_are_not_listed(db_session: AsyncSession) -> None:
    """A Core select skips the ORM soft-delete listener, so the query must filter by hand."""
    team_id = await _team_with(db_session, ("API", "a"), ("OPS", "o"), ("WEB", "w"))
    await db_session.execute(
        update(projects)
        .where(projects.c.team_id == team_id, projects.c.key == "OPS")
        .values(deleted_at=datetime.now(UTC))
    )

    assert await _keys(db_session, team_id, limit=2) == (["API", "WEB"], False)
