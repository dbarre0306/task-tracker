import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.domain.task import Priority, Task, TaskStatus
from app.modules.tasks.persistence.repositories import SqlTaskRepository
from tests.helpers.db import insert_organization, insert_project, insert_user

pytestmark = pytest.mark.db


async def _project_and_reporter(session: AsyncSession) -> tuple[uuid.UUID, Task]:
    org = await insert_organization(session)
    user = await insert_user(session)
    project = await insert_project(session, org.id)
    return project.id, Task(project.id, "API", 1, "Fix login", user.id)


async def test_added_task_round_trips_with_defaults(db_session: AsyncSession) -> None:
    _, task = await _project_and_reporter(db_session)

    await SqlTaskRepository(db_session).add(task)

    stored = (await db_session.execute(select(Task))).scalar_one()
    assert (stored.number, stored.key, stored.title) == (1, "API", "Fix login")[:1] + (
        "API-1",
        "Fix login",
    )
    assert stored.description == ""
    assert (stored.status, stored.priority) == (TaskStatus.TODO, Priority.MEDIUM)
    assert (stored.due_date, stored.created_at is not None) == (None, True)


async def test_duplicate_number_in_a_project_violates_uq_tasks_project_id_number(
    db_session: AsyncSession,
) -> None:
    _, task = await _project_and_reporter(db_session)
    repository = SqlTaskRepository(db_session)
    await repository.add(task)

    with pytest.raises(IntegrityError, match="uq_tasks_project_id_number"):
        await repository.add(Task(task.project_id, "API", 1, "Other", task.reporter_id))


async def _project_with_tasks(
    session: AsyncSession, numbers: tuple[int, ...]
) -> tuple[uuid.UUID, SqlTaskRepository]:
    """A project with tasks of these numbers, and a repository over the session."""
    project_id, first = await _project_and_reporter(session)
    repository = SqlTaskRepository(session)
    for number in numbers:
        await repository.add(Task(project_id, "API", number, f"Task {number}", first.reporter_id))
    return project_id, repository


async def test_deleted_tasks_are_not_returned_by_any_lookup(db_session: AsyncSession) -> None:
    project_id, repository = await _project_with_tasks(db_session, (1, 2, 3))
    live = await repository.get_by_number(project_id, 1)
    doomed = await repository.get_by_number(project_id, 2)
    assert live is not None and doomed is not None
    doomed.deleted_at = datetime.now(UTC)
    await db_session.flush()

    assert await repository.get(doomed.id) is None
    assert await repository.get_by_number(project_id, doomed.number) is None
    assert await repository.get(live.id) is live
