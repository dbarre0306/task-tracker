import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.domain.board import Slot
from app.modules.tasks.domain.task import Task, TaskStatus
from app.modules.tasks.persistence.repositories import SqlTaskRepository
from app.modules.tasks.persistence.tables import tasks
from tests.helpers.db import insert_organization, insert_project, insert_task, insert_user

pytestmark = pytest.mark.db

TODO, DOING, DONE = TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.DONE
SINCE = datetime(2027, 3, 1, tzinfo=UTC)


async def _project(session: AsyncSession) -> tuple[uuid.UUID, uuid.UUID]:
    org = await insert_organization(session)
    reporter = await insert_user(session)
    return (await insert_project(session, org.id)).id, reporter.id


async def test_lock_columns_returns_each_column_in_board_order(db_session: AsyncSession) -> None:
    project_id, reporter = await _project(db_session)
    t1 = await insert_task(db_session, project_id, reporter, 1, position=1)
    t2 = await insert_task(db_session, project_id, reporter, 2, position=0)
    # A tie on position breaks on the number.
    t3 = await insert_task(db_session, project_id, reporter, 3, position=1)
    d1 = await insert_task(db_session, project_id, reporter, 4, status=DOING, position=0)
    gone = await insert_task(db_session, project_id, reporter, 5, position=0)
    gone.deleted_at = datetime.now(UTC)
    await insert_task(db_session, project_id, reporter, 6, status=DONE)
    other_project, _ = await _project(db_session)
    await insert_task(db_session, other_project, reporter, 1)
    await db_session.flush()

    columns = await SqlTaskRepository(db_session).lock_columns(project_id, [TODO, DOING], SINCE)

    assert columns == {
        TODO: [Slot(t2.id, 0), Slot(t1.id, 1), Slot(t3.id, 1)],
        DOING: [Slot(d1.id, 0)],
    }


async def test_lock_columns_lists_an_empty_column(db_session: AsyncSession) -> None:
    project_id, _ = await _project(db_session)

    columns = await SqlTaskRepository(db_session).lock_columns(project_id, [DONE], SINCE)

    assert columns == {DONE: []}


async def test_lock_columns_leaves_out_tasks_finished_before_the_cutoff(
    db_session: AsyncSession,
) -> None:
    project_id, reporter = await _project(db_session)
    old = SINCE - timedelta(seconds=1)
    await insert_task(db_session, project_id, reporter, 1, status=DONE, finished_at=old)
    edge = await insert_task(db_session, project_id, reporter, 2, status=DONE, finished_at=SINCE)
    # An open task stays on the board however old.
    todo = await insert_task(db_session, project_id, reporter, 3, finished_at=None)

    columns = await SqlTaskRepository(db_session).lock_columns(project_id, [DONE, TODO], SINCE)

    assert columns == {DONE: [Slot(edge.id, 0)], TODO: [Slot(todo.id, 0)]}


async def test_set_positions_leaves_versions_alone(db_session: AsyncSession) -> None:
    project_id, reporter = await _project(db_session)
    t1 = await insert_task(db_session, project_id, reporter, 1, position=0)
    t2 = await insert_task(db_session, project_id, reporter, 2, position=1)

    await SqlTaskRepository(db_session).set_positions({t1.id: 1, t2.id: 0})

    rows = await db_session.execute(
        select(tasks.c.number, tasks.c.position, tasks.c.version).order_by(tasks.c.number)
    )
    assert rows.all() == [(1, 1, 1), (2, 0, 1)]


async def test_next_position_is_below_the_bottom_of_the_live_column(
    db_session: AsyncSession,
) -> None:
    project_id, reporter = await _project(db_session)
    repo = SqlTaskRepository(db_session)
    assert await repo.next_position(project_id, TODO) == 0

    await insert_task(db_session, project_id, reporter, 1, position=3)
    gone = await insert_task(db_session, project_id, reporter, 2, position=9)
    gone.deleted_at = datetime.now(UTC)
    await insert_task(db_session, project_id, reporter, 3, status=DOING, position=7)
    await db_session.flush()

    assert await repo.next_position(project_id, TODO) == 4


async def test_lock_reloads_the_task_and_skips_deleted_ones(db_session: AsyncSession) -> None:
    project_id, reporter = await _project(db_session)
    task = await insert_task(db_session, project_id, reporter, 1)
    await SqlTaskRepository(db_session).set_positions({task.id: 5})
    repo = SqlTaskRepository(db_session)

    locked = await repo.lock(task.id)

    assert locked is task
    assert isinstance(locked, Task) and locked.position == 5
    task.deleted_at = datetime.now(UTC)
    await db_session.flush()
    assert await repo.lock(task.id) is None
