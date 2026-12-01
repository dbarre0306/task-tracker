import uuid
from dataclasses import dataclass

import pytest

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.domain.task import Task
from app.modules.tasks.features.list_tasks import handler
from app.modules.tasks.features.list_tasks.handler import ListTasks
from app.modules.tasks.features.list_tasks.unit_of_work import ListTasksUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Role
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
PROJECT = ProjectDTO(id=uuid.uuid4(), org_id=uuid.uuid4(), key="API", name="Public API")


class FakeTasks:
    """Returns the project's tasks and the cursor "next", and remembers what it was asked."""

    def __init__(self, *tasks: Task) -> None:
        self._tasks = tasks
        self.asked: tuple[int, str | None] | None = None

    async def list_for_project(
        self, project_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[Task], str]:
        self.asked = (limit, cursor)
        return [t for t in self._tasks if t.project_id == project_id], "next"


@dataclass
class FakeMembership:
    role: Role


class FakeMemberships:
    def __init__(self, role: Role | None) -> None:
        self._role = role

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> FakeMembership | None:
        return FakeMembership(self._role) if self._role is not None else None


def _task(number: int, project_id: uuid.UUID = PROJECT.id) -> Task:
    return Task(project_id, "API", number, f"Task {number}", reporter_id=uuid.uuid4())


def _uow(
    tasks: FakeTasks | None = None,
    project: ProjectDTO | None = PROJECT,
    role: Role | None = Role.VIEWER,
) -> ListTasksUnitOfWork:
    async def find_project(project_id: uuid.UUID) -> ProjectDTO | None:
        return project

    return fake_uow(
        ListTasksUnitOfWork,
        tasks=tasks or FakeTasks(),
        memberships=FakeMemberships(role),
        find_project=find_project,
    )


def _list(cursor: str = "", limit: int = 25) -> ListTasks:
    return ListTasks(PROJECT.id, cursor, limit)


@pytest.mark.parametrize("role", [Role.VIEWER, Role.CONTRIBUTOR, Role.OWNER])
async def test_every_member_lists_the_projects_tasks(role: Role) -> None:
    mine, other = _task(1), _task(1, uuid.uuid4())

    tasks, _ = await handler.handle(_list(), ACTOR, _uow(FakeTasks(mine, other), role=role))

    assert tasks == [mine]


async def test_passes_the_page_size_and_cursor_on_and_returns_the_next_cursor() -> None:
    fake = FakeTasks(_task(1))

    _, next_cursor = await handler.handle(_list(cursor="abc", limit=5), ACTOR, _uow(fake))

    assert fake.asked == (5, "abc")
    assert next_cursor == "next"


async def test_no_cursor_asks_for_the_first_page() -> None:
    fake = FakeTasks()

    await handler.handle(_list(), ACTOR, _uow(fake))

    assert fake.asked == (25, None)


async def test_unknown_project_is_not_found() -> None:
    with pytest.raises(NotFound):
        await handler.handle(_list(), ACTOR, _uow(FakeTasks(_task(1)), project=None))


async def test_non_member_gets_the_same_not_found_as_an_unknown_project() -> None:
    fake = FakeTasks(_task(1))

    with pytest.raises(NotFound) as unknown:
        await handler.handle(_list(), ACTOR, _uow(fake, project=None, role=None))
    with pytest.raises(NotFound) as outsider:
        await handler.handle(_list(), ACTOR, _uow(fake, role=None))

    assert unknown.value.message == outsider.value.message
    assert fake.asked is None
