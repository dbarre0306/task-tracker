import uuid

import pytest

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.domain.task import Priority, TaskStatus
from app.queries.tasks.list_tasks import handler
from app.queries.tasks.list_tasks.handler import ListTasks
from app.queries.tasks.list_tasks.model import (
    Assignee,
    SortDirection,
    TaskFilter,
    TaskListItem,
    TaskSort,
)
from app.queries.tasks.list_tasks.unit_of_work import ListTasksUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Role
from tests.helpers.authz import authorize_as
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
PROJECT = ProjectDTO(id=uuid.uuid4(), team_id=uuid.uuid4(), key="API", name="Public API")


NO_FILTER = TaskFilter()


class FakeTaskList:
    """Returns the project's tasks and `has_more` true, and remembers what it was asked."""

    def __init__(self, *tasks: TaskListItem) -> None:
        self._tasks = tasks
        self.asked: tuple[TaskFilter, TaskSort, SortDirection, int] | None = None

    async def list_for_project(
        self,
        project_id: uuid.UUID,
        *,
        filters: TaskFilter,
        sort: TaskSort,
        direction: SortDirection,
        limit: int,
    ) -> tuple[list[TaskListItem], bool]:
        self.asked = (filters, sort, direction, limit)
        return [t for t in self._tasks if t.project_id == project_id], True


def _task(
    number: int, project_id: uuid.UUID = PROJECT.id, assignee_name: str | None = None
) -> TaskListItem:
    return TaskListItem(
        id=uuid.uuid4(),
        project_id=project_id,
        number=number,
        key=f"API-{number}",
        title=f"Task {number}",
        description="",
        status=TaskStatus.TODO,
        priority=Priority.MEDIUM,
        reporter_id=uuid.uuid4(),
        assignee=Assignee(uuid.uuid4(), assignee_name) if assignee_name else None,
        due_date=None,
        deleted_at=None,
    )


def _uow(
    tasks: FakeTaskList | None = None,
    project: ProjectDTO | None = PROJECT,
    role: Role | None = Role.VIEWER,
) -> ListTasksUnitOfWork:
    async def find_project(project_id: uuid.UUID) -> ProjectDTO | None:
        return project

    return fake_uow(
        ListTasksUnitOfWork,
        task_list=tasks or FakeTaskList(),
        authorize=authorize_as(role),
        find_project=find_project,
    )


def _list(
    sort: TaskSort = TaskSort.KEY,
    direction: SortDirection = SortDirection.DESC,
    limit: int = 25,
    filters: TaskFilter = NO_FILTER,
) -> ListTasks:
    return ListTasks(PROJECT.id, filters, sort, direction, limit)


@pytest.mark.parametrize("role", [Role.VIEWER, Role.CONTRIBUTOR, Role.OWNER])
async def test_every_member_lists_the_projects_tasks(role: Role) -> None:
    mine, other = _task(1), _task(1, uuid.uuid4())

    page = await handler.handle(_list(), ACTOR, _uow(FakeTaskList(mine, other), role=role))

    assert page.tasks == [mine]


async def test_passes_the_filters_sort_and_page_size_on_and_returns_has_more() -> None:
    fake = FakeTaskList(_task(1))
    filters = TaskFilter(TaskStatus.DONE, Priority.HIGH, "unassigned", "login")

    page = await handler.handle(
        _list(TaskSort.DUE_DATE, SortDirection.ASC, limit=5, filters=filters), ACTOR, _uow(fake)
    )

    assert fake.asked == (filters, TaskSort.DUE_DATE, SortDirection.ASC, 5)
    assert page.has_more is True


async def test_unknown_project_is_not_found() -> None:
    with pytest.raises(NotFound):
        await handler.handle(_list(), ACTOR, _uow(FakeTaskList(_task(1)), project=None))


async def test_non_member_gets_the_same_not_found_as_an_unknown_project() -> None:
    fake = FakeTaskList(_task(1))

    with pytest.raises(NotFound) as unknown:
        await handler.handle(_list(), ACTOR, _uow(fake, project=None, role=None))
    with pytest.raises(NotFound) as outsider:
        await handler.handle(_list(), ACTOR, _uow(fake, role=None))

    assert unknown.value.message == outsider.value.message
    assert fake.asked is None


async def test_returns_the_tasks_with_their_assignee_names_as_the_query_gave_them() -> None:
    named, unassigned = _task(1, assignee_name="Ada Lovelace"), _task(2)

    page = await handler.handle(_list(), ACTOR, _uow(FakeTaskList(named, unassigned)))

    assert [t.assignee.name if t.assignee else None for t in page.tasks] == [
        "Ada Lovelace",
        None,
    ]


@pytest.mark.parametrize("role", [Role.VIEWER, Role.CONTRIBUTOR])
async def test_only_owners_may_list_deleted_tasks(role: Role) -> None:
    fake = FakeTaskList(_task(1))

    with pytest.raises(PermissionDenied):
        await handler.handle(_list(filters=TaskFilter(deleted=True)), ACTOR, _uow(fake, role=role))
    assert fake.asked is None


async def test_an_owner_lists_deleted_tasks() -> None:
    fake = FakeTaskList(_task(1))

    page = await handler.handle(
        _list(filters=TaskFilter(deleted=True)), ACTOR, _uow(fake, role=Role.OWNER)
    )

    assert fake.asked is not None and fake.asked[0].deleted is True
    assert len(page.tasks) == 1
