import uuid
from datetime import UTC, date, datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.domain.task import Priority, TaskStatus
from app.queries.tasks.get_board.model import Assignee, BoardCard
from app.queries.tasks.get_board.query import SqlBoardQuery
from tests.helpers.db import insert_organization, insert_project, insert_task, insert_user

pytestmark = pytest.mark.db

TODO, DOING, DONE = TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.DONE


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
        await insert_task(
            db_session, project_id, reporter, number, status=status, position=position
        )
    gone = await insert_task(db_session, project_id, reporter, 6)
    gone.deleted_at = datetime.now(UTC)
    other, _ = await _project(db_session)
    await insert_task(db_session, other, reporter, 1)
    await db_session.flush()

    cards, has_more = await SqlBoardQuery(db_session).cards(project_id, 10)

    assert [c.key for c in cards] == ["API-3", "API-2", "API-5", "API-4", "API-1"]
    assert has_more is False


async def test_says_when_more_tasks_follow(db_session: AsyncSession) -> None:
    project_id, reporter = await _project(db_session)
    for number in (1, 2, 3):
        await insert_task(db_session, project_id, reporter, number, position=number)

    cards, has_more = await SqlBoardQuery(db_session).cards(project_id, 2)

    assert ([c.number for c in cards], has_more) == ([1, 2], True)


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

    cards, _ = await SqlBoardQuery(db_session).cards(project_id, 10)

    assert cards == [
        BoardCard(
            id=task.id,
            number=1,
            key="API-1",
            title="Task 1",
            status=DOING,
            priority=Priority.URGENT,
            position=4,
            assignee=Assignee(ada.id, "Ada Lovelace"),
            due_date=date(2030, 1, 31),
        )
    ]
