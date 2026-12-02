import uuid
from datetime import UTC, date, datetime

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.domain.task import Priority, Task, TaskStatus
from app.modules.tasks.persistence.tables import tasks
from app.persistence.keyset import encode_cursor
from app.queries.tasks.list_tasks.model import Assignee, TaskListItem
from app.queries.tasks.list_tasks.query import SqlTaskListQuery
from app.shared.domain.errors import DomainValidationError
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

    async def list(self, limit: int = 25, cursor: str | None = None) -> tuple[list[int], str]:
        items, next_cursor = await self.query.list_for_project(self.id, limit=limit, cursor=cursor)
        return [i.number for i in items], next_cursor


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

    assert await project.list() == ([3, 2, 1], "")
    assert await elsewhere.list() == ([1], "")
    assert await project.query.list_for_project(uuid.uuid4(), limit=25, cursor=None) == ([], "")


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

    items, _ = await project.query.list_for_project(project.id, limit=25, cursor=None)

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

    items, _ = await project.query.list_for_project(project.id, limit=25, cursor=None)

    assert items[0].assignee is None


async def test_one_assignee_names_all_their_tasks_without_duplicating_rows(
    db_session: AsyncSession,
) -> None:
    project = await _project(db_session)
    ada = await insert_user(db_session, full_name="Ada")
    for number in (1, 2, 3):
        await project.add(number, assignee_id=ada.id if number != 2 else None)

    items, _ = await project.query.list_for_project(project.id, limit=25, cursor=None)

    assert [(i.number, i.assignee) for i in items] == [
        (3, Assignee(ada.id, "Ada")),
        (2, None),
        (1, Assignee(ada.id, "Ada")),
    ]


async def test_walks_the_pages_without_overlap_or_gaps(db_session: AsyncSession) -> None:
    project = await _project(db_session, *range(1, 8))

    pages: list[list[int]] = []
    cursor: str | None = None
    while True:
        numbers, next_cursor = await project.list(limit=3, cursor=cursor)
        pages.append(numbers)
        if not next_cursor:
            break
        cursor = next_cursor

    assert pages == [[7, 6, 5], [4, 3, 2], [1]]


async def test_a_page_that_ends_exactly_at_the_last_task_has_no_next_cursor(
    db_session: AsyncSession,
) -> None:
    project = await _project(db_session, 1, 2, 3, 4)

    numbers, cursor = await project.list(limit=4)

    assert (len(numbers), cursor) == (4, "")


async def test_a_task_added_after_the_first_page_does_not_shift_the_next_one(
    db_session: AsyncSession,
) -> None:
    project = await _project(db_session, 1, 2, 3, 4)
    _, cursor = await project.list(limit=2)
    await project.add(5)

    numbers, _ = await project.list(limit=2, cursor=cursor)

    assert numbers == [2, 1]


@pytest.mark.parametrize(
    "cursor",
    [
        "%%%garbage",  # not base64
        "bm90LWpzb24",  # base64, not JSON
        "WzFd",  # JSON, but a number and not a string
        encode_cursor(["abc"]),  # not a number
        encode_cursor(["0"]),  # no task has number 0
        encode_cursor(["-3"]),
        encode_cursor(["99999999999999999999"]),  # beyond the database integer
    ],
)
async def test_rejects_a_cursor_it_could_not_have_issued(
    db_session: AsyncSession, cursor: str
) -> None:
    project = await _project(db_session, 1)

    with pytest.raises(DomainValidationError) as rejected:
        await project.list(cursor=cursor)

    assert rejected.value.code == "invalid_cursor"


async def test_deleted_tasks_are_not_listed(db_session: AsyncSession) -> None:
    """A Core select skips the ORM soft-delete listener, so the query must filter by hand."""
    project = await _project(db_session, 1, 2, 3)
    await db_session.execute(
        update(tasks)
        .where(tasks.c.project_id == project.id, tasks.c.number == 2)
        .values(deleted_at=datetime.now(UTC))
    )

    assert await project.list() == ([3, 1], "")
