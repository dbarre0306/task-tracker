import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tags.domain.tag import TagColor
from app.modules.tasks.domain.task import Priority, TaskStatus
from app.queries.tasks.get_board.model import Assignee, BoardCard, ColumnCount, TaskTag
from app.queries.tasks.get_board.query import SqlBoardQuery
from tests.helpers.db import (
    insert_organization,
    insert_project,
    insert_tag,
    insert_task,
    insert_user,
    tag_task,
)
from tests.helpers.statements import count_statements

pytestmark = pytest.mark.db

TODO, DOING, DONE, CANCELLED = TaskStatus
SINCE = datetime(2027, 3, 1, tzinfo=UTC)
RECENT, OLD = SINCE + timedelta(days=1), SINCE - timedelta(days=1)
ALL = {s: 10 for s in TaskStatus}


async def _project(session: AsyncSession) -> tuple[uuid.UUID, uuid.UUID]:
    org = await insert_organization(session)
    reporter = await insert_user(session)
    return (await insert_project(session, org.id)).id, reporter.id


async def test_orders_by_status_then_position_then_number(db_session: AsyncSession) -> None:
    project_id, reporter = await _project(db_session)
    for number, status, position in [
        (1, DONE, 0),
        (2, TODO, 1),
        (3, TODO, 0),
        (4, DOING, 0),
        (5, TODO, 1),
    ]:
        finished = RECENT if status is DONE else None
        await insert_task(
            db_session,
            project_id,
            reporter,
            number,
            status=status,
            position=position,
            finished_at=finished,
        )
    gone = await insert_task(db_session, project_id, reporter, 6)
    gone.deleted_at = datetime.now(UTC)
    other, _ = await _project(db_session)
    await insert_task(db_session, other, reporter, 1)
    await db_session.flush()

    cards = await SqlBoardQuery(db_session).cards(project_id, ALL, SINCE)

    assert [c.key for c in cards] == ["API-3", "API-2", "API-5", "API-4", "API-1"]


async def test_done_and_cancelled_show_the_latest_finished_first(db_session: AsyncSession) -> None:
    project_id, reporter = await _project(db_session)
    for number, status, finished in [
        (1, DONE, RECENT),
        (2, DONE, RECENT + timedelta(hours=2)),
        (3, CANCELLED, RECENT),
        (4, DONE, RECENT + timedelta(hours=1)),
        (5, CANCELLED, RECENT + timedelta(hours=1)),
        (6, DONE, RECENT),  # a tie on the finish time breaks on the number
    ]:
        await insert_task(
            db_session, project_id, reporter, number, status=status, finished_at=finished
        )

    cards = await SqlBoardQuery(db_session).cards(project_id, ALL, SINCE)

    assert [(c.key, c.position) for c in cards] == [
        ("API-2", None),
        ("API-4", None),
        ("API-1", None),
        ("API-6", None),
        ("API-5", None),
        ("API-3", None),
    ]
    assert cards[0].finished_at == RECENT + timedelta(hours=2)


async def test_sends_each_columns_top_cards_up_to_its_limit(db_session: AsyncSession) -> None:
    project_id, reporter = await _project(db_session)
    for number in range(1, 5):
        await insert_task(db_session, project_id, reporter, number, position=number)
    for number in range(5, 8):
        await insert_task(db_session, project_id, reporter, number, status=DONE, finished_at=RECENT)

    limits = ALL | {TODO: 2, DONE: 1}
    cards = await SqlBoardQuery(db_session).cards(project_id, limits, SINCE)

    assert [c.number for c in cards] == [1, 2, 5]


async def test_finished_tasks_before_the_cutoff_are_left_off_but_counted(
    db_session: AsyncSession,
) -> None:
    project_id, reporter = await _project(db_session)
    await insert_task(db_session, project_id, reporter, 1, status=DONE, finished_at=OLD)
    await insert_task(db_session, project_id, reporter, 2, status=DONE, finished_at=RECENT)
    await insert_task(db_session, project_id, reporter, 3, status=CANCELLED, finished_at=OLD)
    await insert_task(db_session, project_id, reporter, 4)
    await insert_task(db_session, project_id, reporter, 5)
    query = SqlBoardQuery(db_session)

    cards = await query.cards(project_id, ALL, SINCE)
    counts = await query.counts(project_id, SINCE)

    assert [c.number for c in cards] == [4, 5, 2]
    assert counts == {
        TODO: ColumnCount(TODO, 2, 0),
        DOING: ColumnCount(DOING, 0, 0),
        DONE: ColumnCount(DONE, 1, 1),
        CANCELLED: ColumnCount(CANCELLED, 0, 1),
    }


async def test_counts_ignore_deleted_tasks_and_other_projects(db_session: AsyncSession) -> None:
    project_id, reporter = await _project(db_session)
    gone = await insert_task(db_session, project_id, reporter, 1)
    gone.deleted_at = datetime.now(UTC)
    other, _ = await _project(db_session)
    await insert_task(db_session, other, reporter, 1)
    await db_session.flush()

    counts = await SqlBoardQuery(db_session).counts(project_id, SINCE)

    assert all((c.total, c.older) == (0, 0) for c in counts.values())


async def test_a_card_has_its_details_and_assignee_name(db_session: AsyncSession) -> None:
    project_id, reporter = await _project(db_session)
    ada = await insert_user(db_session, full_name="Ada Lovelace")
    task = await insert_task(
        db_session,
        project_id,
        reporter,
        1,
        status=DOING,
        priority=Priority.URGENT,
        assignee_id=ada.id,
        due_date=date(2030, 1, 31),
        position=4,
    )

    cards = await SqlBoardQuery(db_session).cards(project_id, ALL, SINCE)

    assert cards == [
        BoardCard(
            id=task.id,
            number=1,
            key="API-1",
            title="Task 1",
            status=DOING,
            priority=Priority.URGENT,
            position=4,
            finished_at=None,
            assignee=Assignee(ada.id, "Ada Lovelace"),
            due_date=date(2030, 1, 31),
        )
    ]


async def test_each_card_has_its_tags_by_name(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    reporter = await insert_user(db_session)
    project = await insert_project(db_session, org.id)
    ui = await insert_tag(db_session, org.id, "UI", TagColor.PURPLE)
    bug = await insert_tag(db_session, org.id, "bug")
    tagged = await insert_task(db_session, project.id, reporter.id, 1, position=0)
    await insert_task(db_session, project.id, reporter.id, 2, position=1)
    await tag_task(db_session, tagged.id, ui.id, bug.id)

    cards = await SqlBoardQuery(db_session).cards(project.id, ALL, SINCE)

    assert [c.tags for c in cards] == [
        (TaskTag(bug.id, "bug", TagColor.RED, True), TaskTag(ui.id, "UI", TagColor.PURPLE, True)),
        (),
    ]


async def test_the_cards_take_the_same_queries_for_one_task_or_many(
    db_session: AsyncSession,
) -> None:
    async def tagged_project(tasks_: int) -> uuid.UUID:
        org = await insert_organization(db_session)
        reporter = await insert_user(db_session)
        project = await insert_project(db_session, org.id)
        tag = await insert_tag(db_session, org.id)
        for number in range(1, tasks_ + 1):
            task = await insert_task(db_session, project.id, reporter.id, number, position=number)
            await tag_task(db_session, task.id, tag.id)
        return project.id

    async def statements_for(project_id: uuid.UUID) -> int:
        with count_statements(db_session) as count:
            cards = await SqlBoardQuery(db_session).cards(project_id, ALL, SINCE)
        assert all(len(c.tags) == 1 for c in cards)
        return count.value

    one = await tagged_project(1)
    many = await tagged_project(10)

    assert await statements_for(one) == await statements_for(many) == 2
