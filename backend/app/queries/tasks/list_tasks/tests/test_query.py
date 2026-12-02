import uuid
from datetime import UTC, date, datetime

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.domain.task import Priority, Task, TaskStatus
from app.modules.tasks.persistence.tables import tasks
from app.queries.tasks.list_tasks.model import Assignee, SortDirection, TaskListItem, TaskSort
from app.queries.tasks.list_tasks.query import SqlTaskListQuery
from tests.helpers.db import insert_organization, insert_project, insert_task, insert_user

pytestmark = pytest.mark.db


class Project:
    """A project with a reporter, and the query over the same session."""

    def __init__(self, session: AsyncSession, project_id: uuid.UUID, reporter_id: uuid.UUID):
        self._session = session
        self.id = project_id
        self.reporter_id = reporter_id
        self.query = SqlTaskListQuery(session)

    async def add(self, number: int, **fields: object) -> Task:
        return await insert_task(self._session, self.id, self.reporter_id, number, **fields)

    async def list(
        self,
        sort: TaskSort = TaskSort.KEY,
        direction: SortDirection = SortDirection.DESC,
        limit: int = 25,
    ) -> tuple[list[int], bool]:
        items, has_more = await self.query.list_for_project(
            self.id, sort=sort, direction=direction, limit=limit
        )
        return [i.number for i in items], has_more


async def _project(session: AsyncSession, *numbers: int) -> Project:
    org = await insert_organization(session)
    reporter = await insert_user(session)
    project = Project(session, (await insert_project(session, org.id)).id, reporter.id)
    # Added out of order, in one transaction (so with equal timestamps): numbers decide.
    for number in numbers:
        await project.add(number)
    return project


async def test_lists_the_projects_tasks_newest_first(db_session: AsyncSession) -> None:
    project = await _project(db_session, 2, 3, 1)
    elsewhere = await _project(db_session, 1)

    assert await project.list() == ([3, 2, 1], False)
    assert await elsewhere.list() == ([1], False)
    assert await project.query.list_for_project(
        uuid.uuid4(), sort=TaskSort.KEY, direction=SortDirection.DESC, limit=25
    ) == ([], False)


async def test_each_item_has_all_the_task_columns(db_session: AsyncSession) -> None:
    project = await _project(db_session)
    ada = await insert_user(db_session, full_name="Ada Lovelace")
    task = await project.add(
        1,
        description="Fix it",
        status=TaskStatus.IN_PROGRESS,
        priority=Priority.URGENT,
        assignee_id=ada.id,
        due_date=date(2030, 1, 31),
    )

    items, _ = await project.query.list_for_project(
        project.id, sort=TaskSort.KEY, direction=SortDirection.DESC, limit=25
    )

    assert items == [
        TaskListItem(
            id=task.id,
            project_id=project.id,
            number=1,
            key="API-1",
            title="Task 1",
            description="Fix it",
            status=TaskStatus.IN_PROGRESS,
            priority=Priority.URGENT,
            reporter_id=project.reporter_id,
            assignee=Assignee(ada.id, "Ada Lovelace"),
            due_date=date(2030, 1, 31),
        )
    ]


async def test_an_unassigned_task_is_listed_with_no_assignee(
    db_session: AsyncSession,
) -> None:
    project = await _project(db_session, 1)

    items, _ = await project.query.list_for_project(
        project.id, sort=TaskSort.KEY, direction=SortDirection.DESC, limit=25
    )

    assert items[0].assignee is None


async def test_one_assignee_names_all_their_tasks_without_duplicating_rows(
    db_session: AsyncSession,
) -> None:
    project = await _project(db_session)
    ada = await insert_user(db_session, full_name="Ada")
    for number in (1, 2, 3):
        await project.add(number, assignee_id=ada.id if number != 2 else None)

    items, _ = await project.query.list_for_project(
        project.id, sort=TaskSort.KEY, direction=SortDirection.DESC, limit=25
    )

    assert [(i.number, i.assignee) for i in items] == [
        (3, Assignee(ada.id, "Ada")),
        (2, None),
        (1, Assignee(ada.id, "Ada")),
    ]


async def test_returns_only_the_first_limit_tasks_and_says_whether_more_follow(
    db_session: AsyncSession,
) -> None:
    project = await _project(db_session, *range(1, 6))

    assert await project.list(limit=3) == ([5, 4, 3], True)
    assert await project.list(limit=5) == ([5, 4, 3, 2, 1], False)
    assert await project.list(limit=6) == ([5, 4, 3, 2, 1], False)


async def test_key_sorts_by_task_number_in_either_direction(db_session: AsyncSession) -> None:
    project = await _project(db_session, 2, 10, 1)

    assert await project.list(TaskSort.KEY, SortDirection.ASC) == ([1, 2, 10], False)
    assert await project.list(TaskSort.KEY, SortDirection.DESC) == ([10, 2, 1], False)


async def test_title_sorts_ignoring_case(db_session: AsyncSession) -> None:
    project = await _project(db_session)
    for number, title in [(1, "banana"), (2, "Cherry"), (3, "apple")]:
        await project.add(number, title=title)

    assert await project.list(TaskSort.TITLE, SortDirection.ASC) == ([3, 1, 2], False)
    assert await project.list(TaskSort.TITLE, SortDirection.DESC) == ([2, 1, 3], False)


async def test_assignee_sorts_by_name_ignoring_case_with_unassigned_last(
    db_session: AsyncSession,
) -> None:
    project = await _project(db_session)
    ada = await insert_user(db_session, full_name="ada")
    bob = await insert_user(db_session, full_name="Bob")
    await project.add(1, assignee_id=bob.id)
    await project.add(2)
    await project.add(3, assignee_id=ada.id)

    assert await project.list(TaskSort.ASSIGNEE, SortDirection.ASC) == ([3, 1, 2], False)
    assert await project.list(TaskSort.ASSIGNEE, SortDirection.DESC) == ([1, 3, 2], False)


async def test_status_sorts_by_workflow_order_not_alphabetically(
    db_session: AsyncSession,
) -> None:
    project = await _project(db_session)
    for number, status in enumerate(
        [TaskStatus.CANCELLED, TaskStatus.DONE, TaskStatus.TODO, TaskStatus.IN_PROGRESS], 1
    ):
        await project.add(number, status=status)

    assert await project.list(TaskSort.STATUS, SortDirection.ASC) == ([3, 4, 2, 1], False)
    assert await project.list(TaskSort.STATUS, SortDirection.DESC) == ([1, 2, 4, 3], False)


async def test_priority_sorts_from_low_to_urgent_not_alphabetically(
    db_session: AsyncSession,
) -> None:
    project = await _project(db_session)
    for number, priority in enumerate(
        [Priority.HIGH, Priority.LOW, Priority.URGENT, Priority.MEDIUM], 1
    ):
        await project.add(number, priority=priority)

    assert await project.list(TaskSort.PRIORITY, SortDirection.ASC) == ([2, 4, 1, 3], False)
    assert await project.list(TaskSort.PRIORITY, SortDirection.DESC) == ([3, 1, 4, 2], False)


async def test_due_date_sorts_with_undated_tasks_last_in_both_directions(
    db_session: AsyncSession,
) -> None:
    project = await _project(db_session)
    await project.add(1, due_date=date(2030, 5, 1))
    await project.add(2)
    await project.add(3, due_date=date(2030, 1, 1))

    assert await project.list(TaskSort.DUE_DATE, SortDirection.ASC) == ([3, 1, 2], False)
    assert await project.list(TaskSort.DUE_DATE, SortDirection.DESC) == ([1, 3, 2], False)


async def test_ties_break_on_the_task_number_in_either_direction(
    db_session: AsyncSession,
) -> None:
    project = await _project(db_session, 3, 1, 2)

    assert await project.list(TaskSort.PRIORITY, SortDirection.ASC) == ([1, 2, 3], False)
    assert await project.list(TaskSort.PRIORITY, SortDirection.DESC) == ([1, 2, 3], False)


async def test_deleted_tasks_are_not_listed(db_session: AsyncSession) -> None:
    """A Core select skips the ORM soft-delete listener, so the query must filter by hand."""
    project = await _project(db_session, 1, 2, 3)
    await db_session.execute(
        update(tasks)
        .where(tasks.c.project_id == project.id, tasks.c.number == 2)
        .values(deleted_at=datetime.now(UTC))
    )

    assert await project.list() == ([3, 1], False)
