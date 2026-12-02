import uuid
from dataclasses import dataclass

import pytest

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.domain.task import Priority, TaskStatus
from app.queries.tasks.list_tasks import handler
from app.queries.tasks.list_tasks.handler import ListTasks
from app.queries.tasks.list_tasks.model import Assignee, SortDirection, TaskListItem, TaskSort
from app.queries.tasks.list_tasks.unit_of_work import ListTasksUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Role
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
PROJECT = ProjectDTO(id=uuid.uuid4(), org_id=uuid.uuid4(), key="API", name="Public API")


class FakeTaskList:
    """Returns the project's tasks and `has_more` true, and remembers what it was asked."""

    def __init__(self, *tasks: TaskListItem) -> None:
        self._tasks = tasks
        self.asked: tuple[TaskSort, SortDirection, int] | None = None

    async def list_for_project(
        self, project_id: uuid.UUID, *, sort: TaskSort, direction: SortDirection, limit: int
    ) -> tuple[list[TaskListItem], bool]:
        self.asked = (sort, direction, limit)
        return [t for t in self._tasks if t.project_id == project_id], True


@dataclass
class FakeMembership:
    role: Role


class FakeMemberships:
    def __init__(self, role: Role | None) -> None:
        self._role = role

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> FakeMembership | None:
        return FakeMembership(self._role) if self._role is not None else None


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
        memberships=FakeMemberships(role),
        find_project=find_project,
    )


def _list(
    sort: TaskSort = TaskSort.KEY, direction: SortDirection = SortDirection.DESC, limit: int = 25
) -> ListTasks:
    return ListTasks(PROJECT.id, sort, direction, limit)


@pytest.mark.parametrize("role", [Role.VIEWER, Role.CONTRIBUTOR, Role.OWNER])
async def test_every_member_lists_the_projects_tasks(role: Role) -> None:
    mine, other = _task(1), _task(1, uuid.uuid4())

    page = await handler.handle(_list(), ACTOR, _uow(FakeTaskList(mine, other), role=role))

    assert page.tasks == [mine]


async def test_passes_the_sort_and_page_size_on_and_returns_has_more() -> None:
    fake = FakeTaskList(_task(1))

    page = await handler.handle(
        _list(TaskSort.DUE_DATE, SortDirection.ASC, limit=5), ACTOR, _uow(fake)
    )

    assert fake.asked == (TaskSort.DUE_DATE, SortDirection.ASC, 5)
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
