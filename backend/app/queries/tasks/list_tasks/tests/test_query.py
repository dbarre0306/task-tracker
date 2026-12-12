import uuid
from datetime import UTC, date, datetime

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tags.domain.tag import TagColor
from app.modules.tasks.domain.task import Priority, Task, TaskStatus
from app.modules.tasks.persistence.tables import tasks
from app.queries.tasks.list_tasks.model import (
    UNASSIGNED,
    Assignee,
    SortDirection,
    TaskFilter,
    TaskListItem,
    TaskSort,
    TaskTag,
)
from app.queries.tasks.list_tasks.query import SqlTaskListQuery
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


NO_FILTER = TaskFilter()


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
        filters: TaskFilter = NO_FILTER,
    ) -> tuple[list[int], bool]:
        items, has_more = await self.query.list_for_project(
            self.id, filters=filters, sort=sort, direction=direction, limit=limit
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
        uuid.uuid4(),
        filters=TaskFilter(),
        sort=TaskSort.KEY,
        direction=SortDirection.DESC,
        limit=25,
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
        project.id, filters=TaskFilter(), sort=TaskSort.KEY, direction=SortDirection.DESC, limit=25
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
            deleted_at=None,
        )
    ]


async def test_an_unassigned_task_is_listed_with_no_assignee(
    db_session: AsyncSession,
) -> None:
    project = await _project(db_session, 1)

    items, _ = await project.query.list_for_project(
        project.id, filters=TaskFilter(), sort=TaskSort.KEY, direction=SortDirection.DESC, limit=25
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
        project.id, filters=TaskFilter(), sort=TaskSort.KEY, direction=SortDirection.DESC, limit=25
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


async def _filter(project: Project, filters: TaskFilter) -> list[int]:
    numbers, _ = await project.list(filters=filters)
    return numbers


async def test_status_and_priority_filters_keep_only_matching_tasks(
    db_session: AsyncSession,
) -> None:
    project = await _project(db_session)
    await project.add(1, status=TaskStatus.DONE, priority=Priority.HIGH)
    await project.add(2, status=TaskStatus.DONE, priority=Priority.LOW)
    await project.add(3, status=TaskStatus.TODO, priority=Priority.HIGH)

    assert await _filter(project, TaskFilter(status=TaskStatus.DONE)) == [2, 1]
    assert await _filter(project, TaskFilter(priority=Priority.HIGH)) == [3, 1]
    done_and_high = TaskFilter(status=TaskStatus.DONE, priority=Priority.HIGH)
    assert await _filter(project, done_and_high) == [1]
    assert await _filter(project, TaskFilter(status=TaskStatus.CANCELLED)) == []


async def test_assignee_filter_keeps_one_users_tasks_or_the_unassigned_ones(
    db_session: AsyncSession,
) -> None:
    project = await _project(db_session)
    ada = await insert_user(db_session, full_name="Ada")
    bob = await insert_user(db_session, full_name="Bob")
    await project.add(1, assignee_id=ada.id)
    await project.add(2)
    await project.add(3, assignee_id=bob.id)
    await project.add(4, assignee_id=ada.id)

    assert await _filter(project, TaskFilter(assignee=ada.id)) == [4, 1]
    assert await _filter(project, TaskFilter(assignee=UNASSIGNED)) == [2]
    assert await _filter(project, TaskFilter(assignee=uuid.uuid4())) == []


async def test_text_matches_key_or_title_ignoring_case(db_session: AsyncSession) -> None:
    project = await _project(db_session)
    await project.add(1, title="Fix LOGIN page")
    # The description is not searched.
    await project.add(2, title="Other", description="the login times out")
    await project.add(3, title="Unrelated")
    await project.add(12, title="Twelve")

    assert await _filter(project, TaskFilter(text="login")) == [1]
    assert await _filter(project, TaskFilter(text="api-1")) == [12, 1]
    assert await _filter(project, TaskFilter(text="API-12")) == [12]
    assert await _filter(project, TaskFilter(text="nothing like it")) == []


async def test_text_treats_like_wildcards_literally(db_session: AsyncSession) -> None:
    project = await _project(db_session)
    await project.add(1, title="100% done")
    await project.add(2, title="1000 done")
    await project.add(3, title="snake_case")
    await project.add(4, title="snakeXcase")

    assert await _filter(project, TaskFilter(text="0%")) == [1]
    assert await _filter(project, TaskFilter(text="e_c")) == [3]


async def test_filters_combine_with_the_sort_and_limit(db_session: AsyncSession) -> None:
    project = await _project(db_session)
    for number, title in [(1, "b bug"), (2, "a bug"), (3, "c feature"), (4, "c bug")]:
        await project.add(number, title=title)

    assert await project.list(
        TaskSort.TITLE, SortDirection.ASC, limit=2, filters=TaskFilter(text="bug")
    ) == ([2, 1], True)


async def test_deleted_lists_only_the_deleted_tasks_and_says_when_they_were_deleted(
    db_session: AsyncSession,
) -> None:
    project = await _project(db_session, 1, 2, 3, 4)
    deleted_at = datetime(2030, 2, 1, 12, tzinfo=UTC)
    await db_session.execute(
        update(tasks)
        .where(tasks.c.project_id == project.id, tasks.c.number.in_([2, 3]))
        .values(deleted_at=deleted_at)
    )

    items, _ = await project.query.list_for_project(
        project.id,
        filters=TaskFilter(deleted=True),
        sort=TaskSort.KEY,
        direction=SortDirection.DESC,
        limit=25,
    )

    assert [(i.number, i.deleted_at) for i in items] == [(3, deleted_at), (2, deleted_at)]
    assert await _filter(project, TaskFilter()) == [4, 1]
    assert await _filter(project, TaskFilter(deleted=True, text="Task 2")) == [2]
    assert await _filter(project, TaskFilter(deleted=True, text="Task 1")) == []


async def _tagged_project(session: AsyncSession, tasks_: int) -> uuid.UUID:
    """A project with `tasks_` tasks, each with two tags of its org."""
    org = await insert_organization(session)
    reporter = await insert_user(session)
    project = await insert_project(session, org.id)
    bug = await insert_tag(session, org.id, "Bug")
    ui = await insert_tag(session, org.id, "UI")
    for number in range(1, tasks_ + 1):
        task = await insert_task(session, project.id, reporter.id, number)
        await tag_task(session, task.id, bug.id, ui.id)
    return project.id


async def test_each_task_has_its_tags_by_name_inactive_ones_included(
    db_session: AsyncSession,
) -> None:
    org = await insert_organization(db_session)
    reporter = await insert_user(db_session)
    project = await insert_project(db_session, org.id)
    zed = await insert_tag(db_session, org.id, "zed", TagColor.BLUE)
    api = await insert_tag(db_session, org.id, "API", TagColor.GREEN, is_active=False)
    tagged = await insert_task(db_session, project.id, reporter.id, 1)
    await insert_task(db_session, project.id, reporter.id, 2)
    await tag_task(db_session, tagged.id, zed.id, api.id)

    items, _ = await SqlTaskListQuery(db_session).list_for_project(
        project.id, filters=NO_FILTER, sort=TaskSort.KEY, direction=SortDirection.ASC, limit=25
    )

    assert [i.tags for i in items] == [
        (
            TaskTag(api.id, "API", TagColor.GREEN, False),
            TaskTag(zed.id, "zed", TagColor.BLUE, True),
        ),
        (),
    ]


async def test_listing_tagged_tasks_takes_the_same_queries_for_one_task_or_many(
    db_session: AsyncSession,
) -> None:
    query = SqlTaskListQuery(db_session)

    async def statements_for(project_id: uuid.UUID) -> int:
        with count_statements(db_session) as count:
            items, _ = await query.list_for_project(
                project_id,
                filters=NO_FILTER,
                sort=TaskSort.KEY,
                direction=SortDirection.ASC,
                limit=25,
            )
        assert all(len(i.tags) == 2 for i in items)
        return count.value

    one = await _tagged_project(db_session, 1)
    many = await _tagged_project(db_session, 10)

    assert await statements_for(one) == await statements_for(many) == 2


async def test_the_tags_filter_keeps_tasks_with_any_of_the_tags_once_each(
    db_session: AsyncSession,
) -> None:
    org = await insert_organization(db_session)
    reporter = await insert_user(db_session)
    project_id = (await insert_project(db_session, org.id)).id
    project = Project(db_session, project_id, reporter.id)
    bug = await insert_tag(db_session, org.id, "Bug")
    ui = await insert_tag(db_session, org.id, "UI")
    docs = await insert_tag(db_session, org.id, "Docs")
    only_bug, only_ui, both, only_docs, untagged = [await project.add(n) for n in range(1, 6)]
    await tag_task(db_session, only_bug.id, bug.id)
    await tag_task(db_session, only_ui.id, ui.id)
    await tag_task(db_session, both.id, bug.id, ui.id)
    await tag_task(db_session, only_docs.id, docs.id)

    either = TaskFilter(tags=frozenset({bug.id, ui.id}))
    assert await project.list(filters=either) == ([3, 2, 1], False)
    assert await project.list(filters=TaskFilter(tags=frozenset({docs.id}))) == ([4], False)
    assert await project.list(filters=TaskFilter(tags=frozenset({uuid.uuid4()}))) == ([], False)
    assert await project.list() == ([5, 4, 3, 2, 1], False)
    assert untagged.number == 5


async def test_the_tags_filter_combines_with_the_other_filters(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    reporter = await insert_user(db_session)
    project_id = (await insert_project(db_session, org.id)).id
    project = Project(db_session, project_id, reporter.id)
    bug = await insert_tag(db_session, org.id, "Bug")
    urgent_bug = await project.add(1, priority=Priority.URGENT)
    low_bug = await project.add(2, priority=Priority.LOW)
    await project.add(3, priority=Priority.URGENT)
    await tag_task(db_session, urgent_bug.id, bug.id)
    await tag_task(db_session, low_bug.id, bug.id)

    urgent_bugs = TaskFilter(priority=Priority.URGENT, tags=frozenset({bug.id}))
    assert await project.list(filters=urgent_bugs) == ([1], False)
