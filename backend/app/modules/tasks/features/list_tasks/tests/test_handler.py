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
    def __init__(self, *tasks: Task) -> None:
        self._tasks = tasks

    async def list_for_project(self, project_id: uuid.UUID) -> list[Task]:
        return [t for t in self._tasks if t.project_id == project_id]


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
    *tasks: Task, project: ProjectDTO | None = PROJECT, role: Role | None = Role.VIEWER
) -> ListTasksUnitOfWork:
    async def find_project(project_id: uuid.UUID) -> ProjectDTO | None:
        return project

    return fake_uow(
        ListTasksUnitOfWork,
        tasks=FakeTasks(*tasks),
        memberships=FakeMemberships(role),
        find_project=find_project,
    )


@pytest.mark.parametrize("role", [Role.VIEWER, Role.CONTRIBUTOR, Role.OWNER])
async def test_every_member_lists_the_projects_tasks(role: Role) -> None:
    mine, other = _task(1), _task(1, uuid.uuid4())

    tasks = await handler.handle(ListTasks(PROJECT.id), ACTOR, _uow(mine, other, role=role))

    assert tasks == [mine]


async def test_project_without_tasks_lists_nothing() -> None:
    assert await handler.handle(ListTasks(PROJECT.id), ACTOR, _uow()) == []


async def test_unknown_project_is_not_found() -> None:
    with pytest.raises(NotFound):
        await handler.handle(ListTasks(PROJECT.id), ACTOR, _uow(_task(1), project=None))


async def test_non_member_gets_the_same_not_found_as_an_unknown_project() -> None:
    with pytest.raises(NotFound) as unknown:
        await handler.handle(ListTasks(PROJECT.id), ACTOR, _uow(project=None, role=None))
    with pytest.raises(NotFound) as outsider:
        await handler.handle(ListTasks(PROJECT.id), ACTOR, _uow(_task(1), role=None))

    assert unknown.value.message == outsider.value.message
