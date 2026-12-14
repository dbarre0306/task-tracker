import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tags.domain.tag import TagColor
from app.queries.tags.list_tags.model import ActiveFilter, SortDirection, TagListItem, TagSort
from app.queries.tags.list_tags.query import SqlTagListQuery
from tests.helpers.db import (
    insert_project,
    insert_tag,
    insert_task,
    insert_team,
    insert_user,
    tag_task,
)

pytestmark = pytest.mark.db


async def _team_with(session: AsyncSession, *tags_: tuple[str, bool]) -> uuid.UUID:
    """A team with the given (name, is_active) tags, added out of order in one transaction."""
    team = await insert_team(session)
    for name, is_active in tags_:
        await insert_tag(session, team.id, name, is_active=is_active)
    return team.id


async def _names(
    session: AsyncSession,
    team_id: uuid.UUID,
    *,
    text: str = "",
    active: ActiveFilter = ActiveFilter.ALL,
    sort: TagSort = TagSort.NAME,
    direction: SortDirection = SortDirection.ASC,
    limit: int = 25,
) -> tuple[list[str], bool]:
    items, has_more = await SqlTagListQuery(session).list_for_team(
        team_id, text=text, active=active, sort=sort, direction=direction, limit=limit
    )
    return [i.name for i in items], has_more


async def test_lists_only_the_teams_tags_by_name_ignoring_case(db_session: AsyncSession) -> None:
    team_id = await _team_with(db_session, ("chore", True), ("Bug", True), ("api", False))
    elsewhere = await _team_with(db_session, ("Zed", True))

    assert await _names(db_session, team_id) == (["api", "Bug", "chore"], False)
    assert await _names(db_session, elsewhere) == (["Zed"], False)
    assert await _names(db_session, uuid.uuid4()) == ([], False)


async def test_each_item_has_the_id_team_name_color_and_state(db_session: AsyncSession) -> None:
    team = await insert_team(db_session)
    tag = await insert_tag(db_session, team.id, "Bug", TagColor.BLUE, is_active=False)

    items, _ = await SqlTagListQuery(db_session).list_for_team(
        team.id,
        text="",
        active=ActiveFilter.ALL,
        sort=TagSort.NAME,
        direction=SortDirection.ASC,
        limit=25,
    )

    assert items == [TagListItem(tag.id, team.id, "Bug", TagColor.BLUE, False)]


async def test_sorts_by_name_descending(db_session: AsyncSession) -> None:
    team_id = await _team_with(db_session, ("b", True), ("A", True), ("c", True))

    names, _ = await _names(db_session, team_id, direction=SortDirection.DESC)

    assert names == ["c", "b", "A"]


@pytest.mark.parametrize(
    ("direction", "expected"),
    [
        (SortDirection.ASC, ["Bug", "Docs", "Legacy", "Old"]),
        (SortDirection.DESC, ["Legacy", "Old", "Bug", "Docs"]),
    ],
)
async def test_sorts_by_state_then_name(
    db_session: AsyncSession, direction: SortDirection, expected: list[str]
) -> None:
    team_id = await _team_with(
        db_session, ("Old", False), ("Docs", True), ("Legacy", False), ("Bug", True)
    )

    names, _ = await _names(db_session, team_id, sort=TagSort.ACTIVE, direction=direction)

    assert names == expected


@pytest.mark.parametrize(
    ("active", "expected"),
    [
        (ActiveFilter.ALL, ["Bug", "Docs", "Old"]),
        (ActiveFilter.ACTIVE, ["Bug", "Docs"]),
        (ActiveFilter.INACTIVE, ["Old"]),
    ],
)
async def test_filters_by_state(
    db_session: AsyncSession, active: ActiveFilter, expected: list[str]
) -> None:
    team_id = await _team_with(db_session, ("Old", False), ("Docs", True), ("Bug", True))

    assert await _names(db_session, team_id, active=active) == (expected, False)


async def test_search_matches_the_name_anywhere_ignoring_case(db_session: AsyncSession) -> None:
    team_id = await _team_with(db_session, ("Bugfix", True), ("Debug", False), ("Chore", True))

    assert await _names(db_session, team_id, text="BUG") == (["Bugfix", "Debug"], False)
    assert await _names(db_session, team_id, text="bug", active=ActiveFilter.INACTIVE) == (
        ["Debug"],
        False,
    )


async def test_search_treats_wildcards_literally(db_session: AsyncSession) -> None:
    team_id = await _team_with(db_session, ("100%", True), ("1000", True), ("a_b", True))

    assert await _names(db_session, team_id, text="%") == (["100%"], False)
    assert await _names(db_session, team_id, text="_") == (["a_b"], False)


async def test_limit_cuts_the_page_and_says_more_follow(db_session: AsyncSession) -> None:
    team_id = await _team_with(db_session, ("c", True), ("a", True), ("b", True))

    assert await _names(db_session, team_id, limit=2) == (["a", "b"], True)
    assert await _names(db_session, team_id, limit=3) == (["a", "b", "c"], False)


async def test_counts_the_live_tasks_of_live_projects_that_have_each_tag(
    db_session: AsyncSession,
) -> None:
    team = await insert_team(db_session)
    user = await insert_user(db_session)
    bug = await insert_tag(db_session, team.id, "Bug")
    docs = await insert_tag(db_session, team.id, "Docs")
    unused = await insert_tag(db_session, team.id, "Unused")
    live = await insert_project(db_session, team.id, "API")
    gone = await insert_project(db_session, team.id, "OLD")
    gone.deleted_at = datetime.now(UTC)
    first = await insert_task(db_session, live.id, user.id, 1)
    second = await insert_task(db_session, live.id, user.id, 2)
    deleted = await insert_task(db_session, live.id, user.id, 3)
    deleted.deleted_at = datetime.now(UTC)
    in_gone = await insert_task(db_session, gone.id, user.id, 1)
    await tag_task(db_session, first.id, bug.id, docs.id)
    await tag_task(db_session, second.id, bug.id)
    await tag_task(db_session, deleted.id, bug.id, docs.id)
    await tag_task(db_session, in_gone.id, bug.id)
    await db_session.flush()

    items, _ = await SqlTagListQuery(db_session).list_for_team(
        team.id,
        text="",
        active=ActiveFilter.ALL,
        sort=TagSort.NAME,
        direction=SortDirection.ASC,
        limit=25,
    )

    assert {i.id: i.task_count for i in items} == {bug.id: 2, docs.id: 1, unused.id: 0}
