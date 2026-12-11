import uuid
from datetime import UTC, date, datetime

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tags.domain.tag import TagColor
from app.modules.tasks.domain.task import Priority, TaskStatus
from app.modules.tasks.persistence.tables import tasks
from app.queries.tasks.get_task_by_key.model import Assignee, TaskDetail, TaskTag
from app.queries.tasks.get_task_by_key.query import SqlTaskDetailQuery
from tests.helpers.db import (
    insert_organization,
    insert_project,
    insert_tag,
    insert_task,
    insert_user,
    tag_task,
)

pytestmark = pytest.mark.db


async def _project_and_reporter(session: AsyncSession) -> tuple[uuid.UUID, uuid.UUID]:
    org = await insert_organization(session)
    reporter = await insert_user(session)
    return (await insert_project(session, org.id)).id, reporter.id


async def test_returns_all_the_task_columns_with_its_assignee(db_session: AsyncSession) -> None:
    project_id, reporter_id = await _project_and_reporter(db_session)
    ada = await insert_user(db_session, full_name="Ada Lovelace")
    task = await insert_task(
        db_session,
        project_id,
        reporter_id,
        3,
        description="Fix it",
        status=TaskStatus.IN_PROGRESS,
        priority=Priority.URGENT,
        assignee_id=ada.id,
        due_date=date(2030, 1, 31),
    )

    found = await SqlTaskDetailQuery(db_session).get_by_number(project_id, 3)

    assert found == TaskDetail(
        id=task.id,
        project_id=project_id,
        number=3,
        key="API-3",
        title="Task 3",
        description="Fix it",
        status=TaskStatus.IN_PROGRESS,
        priority=Priority.URGENT,
        reporter_id=reporter_id,
        assignee=Assignee(ada.id, "Ada Lovelace"),
        due_date=date(2030, 1, 31),
        version=1,
    )


async def test_an_unassigned_task_has_no_assignee(db_session: AsyncSession) -> None:
    project_id, reporter_id = await _project_and_reporter(db_session)
    await insert_task(db_session, project_id, reporter_id, 1)

    found = await SqlTaskDetailQuery(db_session).get_by_number(project_id, 1)

    assert found is not None and found.assignee is None


async def test_finds_only_the_number_in_that_project(db_session: AsyncSession) -> None:
    project_id, reporter_id = await _project_and_reporter(db_session)
    other_project_id, _ = await _project_and_reporter(db_session)
    await insert_task(db_session, project_id, reporter_id, 1)
    query = SqlTaskDetailQuery(db_session)

    assert await query.get_by_number(project_id, 2) is None
    assert await query.get_by_number(other_project_id, 1) is None


async def test_a_deleted_task_is_none(db_session: AsyncSession) -> None:
    """A Core select skips the ORM soft-delete listener, so the query must filter by hand."""
    project_id, reporter_id = await _project_and_reporter(db_session)
    task = await insert_task(db_session, project_id, reporter_id, 1)
    await db_session.execute(
        update(tasks).where(tasks.c.id == task.id).values(deleted_at=datetime.now(UTC))
    )

    assert await SqlTaskDetailQuery(db_session).get_by_number(project_id, 1) is None


async def test_the_task_has_its_tags_by_name(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    reporter = await insert_user(db_session)
    project = await insert_project(db_session, org.id)
    ui = await insert_tag(db_session, org.id, "UI")
    old = await insert_tag(db_session, org.id, "old", TagColor.GRAY, is_active=False)
    task = await insert_task(db_session, project.id, reporter.id, 1)
    await tag_task(db_session, task.id, ui.id, old.id)

    found = await SqlTaskDetailQuery(db_session).get_by_number(project.id, 1)

    assert found is not None
    assert found.tags == (
        TaskTag(old.id, "old", TagColor.GRAY, False),
        TaskTag(ui.id, "UI", TagColor.RED, True),
    )
