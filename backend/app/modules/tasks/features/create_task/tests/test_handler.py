import uuid
from dataclasses import dataclass

import pytest

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.domain.task import Priority, Task, TaskStatus
from app.modules.tasks.features.create_task import handler
from app.modules.tasks.features.create_task.handler import CreateTask
from app.modules.tasks.features.create_task.unit_of_work import CreateTaskUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Role
from tests.helpers.uow import fake_uow


class FakeTasks:
    def __init__(self, next_number: int = 1) -> None:
        self._next_number = next_number
        self.added: list[Task] = []

    async def next_number(self, project_id: uuid.UUID) -> int:
        return self._next_number

    async def add(self, task: Task) -> None:
        self.added.append(task)


@dataclass
class FakeMembership:
    role: Role


class FakeMemberships:
    def __init__(self, role: Role | None) -> None:
        self._role = role

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> FakeMembership | None:
        return FakeMembership(self._role) if self._role is not None else None


def _project(project_id: uuid.UUID) -> ProjectDTO:
    return ProjectDTO(id=project_id, org_id=uuid.uuid4(), key="API", name="Public API")


def _uow(tasks: FakeTasks, project: ProjectDTO | None, role: Role | None) -> CreateTaskUnitOfWork:
    async def find_project(project_id: uuid.UUID) -> ProjectDTO | None:
        return project

    return fake_uow(
        CreateTaskUnitOfWork,
        tasks=tasks,
        memberships=FakeMemberships(role),
        find_project=find_project,
    )


async def test_creates_a_default_task_in_the_project() -> None:
    project_id, actor, tasks = uuid.uuid4(), Actor(uuid.uuid4()), FakeTasks(next_number=7)
    uow = _uow(tasks, _project(project_id), Role.CONTRIBUTOR)

    task = await handler.handle(CreateTask(project_id, "Fix login"), actor, uow)

    assert tasks.added == [task]
    assert (task.project_id, task.number, task.title) == (project_id, 7, "Fix login")
    assert task.reporter_id == actor.user_id
    assert (task.status, task.priority) == (TaskStatus.TODO, Priority.MEDIUM)


async def test_unknown_project_is_not_found() -> None:
    tasks = FakeTasks()
    uow = _uow(tasks, None, Role.OWNER)

    with pytest.raises(NotFound):
        await handler.handle(CreateTask(uuid.uuid4(), "x"), Actor(uuid.uuid4()), uow)

    assert tasks.added == []


async def test_non_member_gets_the_same_not_found_as_an_unknown_project() -> None:
    project_id, tasks = uuid.uuid4(), FakeTasks()
    actor = Actor(uuid.uuid4())
    missing = _uow(tasks, None, None)
    foreign = _uow(tasks, _project(project_id), None)

    with pytest.raises(NotFound) as unknown:
        await handler.handle(CreateTask(project_id, "x"), actor, missing)
    with pytest.raises(NotFound) as outsider:
        await handler.handle(CreateTask(project_id, "x"), actor, foreign)

    assert unknown.value.message == outsider.value.message
    assert tasks.added == []


async def test_viewer_cannot_create() -> None:
    project_id, tasks = uuid.uuid4(), FakeTasks()
    uow = _uow(tasks, _project(project_id), Role.VIEWER)

    with pytest.raises(PermissionDenied):
        await handler.handle(CreateTask(project_id, "x"), Actor(uuid.uuid4()), uow)

    assert tasks.added == []
