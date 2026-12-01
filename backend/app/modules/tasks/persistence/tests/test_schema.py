import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.domain.task import Priority, Task, TaskStatus
from app.modules.tasks.persistence.repositories import SqlTaskRepository
from app.persistence.keyset import encode_cursor
from app.shared.domain.errors import DomainValidationError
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
    # Added out of order, in one transaction (so with equal timestamps): numbers decide.
    for number in numbers:
        await repository.add(Task(project_id, "API", number, f"Task {number}", first.reporter_id))
    return project_id, repository


async def test_list_for_project_returns_its_tasks_newest_first(db_session: AsyncSession) -> None:
    project_id, repository = await _project_with_tasks(db_session, (2, 3, 1))
    other_project_id, elsewhere = await _project_and_reporter(db_session)
    await repository.add(elsewhere)

    tasks, cursor = await repository.list_for_project(project_id, limit=25, cursor=None)

    assert [t.number for t in tasks] == [3, 2, 1]
    assert cursor == ""
    others, _ = await repository.list_for_project(other_project_id, limit=25, cursor=None)
    assert [t.number for t in others] == [1]
    assert await repository.list_for_project(uuid.uuid4(), limit=25, cursor=None) == ([], "")


async def test_list_for_project_walks_the_pages_without_overlap_or_gaps(
    db_session: AsyncSession,
) -> None:
    project_id, repository = await _project_with_tasks(db_session, tuple(range(1, 8)))

    pages: list[list[int]] = []
    cursor: str | None = None
    while True:
        tasks, next_cursor = await repository.list_for_project(project_id, limit=3, cursor=cursor)
        pages.append([t.number for t in tasks])
        if not next_cursor:
            break
        cursor = next_cursor

    assert pages == [[7, 6, 5], [4, 3, 2], [1]]


async def test_a_page_that_ends_exactly_at_the_last_task_has_no_next_cursor(
    db_session: AsyncSession,
) -> None:
    project_id, repository = await _project_with_tasks(db_session, (1, 2, 3, 4))

    tasks, cursor = await repository.list_for_project(project_id, limit=4, cursor=None)

    assert (len(tasks), cursor) == (4, "")


async def test_a_task_added_after_the_first_page_does_not_shift_the_next_one(
    db_session: AsyncSession,
) -> None:
    project_id, repository = await _project_with_tasks(db_session, (1, 2, 3, 4))
    _, cursor = await repository.list_for_project(project_id, limit=2, cursor=None)
    reporter_id = (await repository.list_for_project(project_id, limit=1, cursor=None))[0][
        0
    ].reporter_id
    await repository.add(Task(project_id, "API", 5, "Newest", reporter_id))

    tasks, _ = await repository.list_for_project(project_id, limit=2, cursor=cursor)

    assert [t.number for t in tasks] == [2, 1]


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
async def test_list_for_project_rejects_a_cursor_it_could_not_have_issued(
    db_session: AsyncSession, cursor: str
) -> None:
    project_id, repository = await _project_with_tasks(db_session, (1,))

    with pytest.raises(DomainValidationError) as rejected:
        await repository.list_for_project(project_id, limit=25, cursor=cursor)

    assert rejected.value.code == "invalid_cursor"


async def test_deleted_tasks_are_not_returned_by_any_lookup(db_session: AsyncSession) -> None:
    project_id, repository = await _project_with_tasks(db_session, (1, 2, 3))
    live, doomed, _ = (await repository.list_for_project(project_id, limit=3, cursor=None))[0][::-1]
    doomed.deleted_at = datetime.now(UTC)
    await db_session.flush()

    assert await repository.get(doomed.id) is None
    assert await repository.get_by_number(project_id, doomed.number) is None
    listed, _ = await repository.list_for_project(project_id, limit=25, cursor=None)
    assert [t.number for t in listed] == [3, 1]
    assert await repository.get(live.id) is live
