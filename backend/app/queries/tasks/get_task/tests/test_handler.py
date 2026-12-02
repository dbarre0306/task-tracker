import uuid
from dataclasses import dataclass

import pytest

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.domain.task import Priority, TaskStatus
from app.queries.tasks.get_task import handler
from app.queries.tasks.get_task.handler import GetTask
from app.queries.tasks.get_task.model import Assignee, TaskDetail
from app.queries.tasks.get_task.unit_of_work import GetTaskUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Role
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())


class FakeTaskDetail:
    def __init__(self, *tasks: TaskDetail) -> None:
        self._tasks = {t.id: t for t in tasks}

    async def get(self, task_id: uuid.UUID) -> TaskDetail | None:
        return self._tasks.get(task_id)


@dataclass
class FakeMembership:
    role: Role


class FakeMemberships:
    def __init__(self, role: Role | None) -> None:
        self._role = role

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> FakeMembership | None:
        return FakeMembership(self._role) if self._role is not None else None


def _task(project_id: uuid.UUID, assignee: Assignee | None = None) -> TaskDetail:
    return TaskDetail(
        id=uuid.uuid4(),
        project_id=project_id,
        number=7,
        key="API-7",
        title="Fix login",
        description="",
        status=TaskStatus.TODO,
        priority=Priority.MEDIUM,
        reporter_id=uuid.uuid4(),
        assignee=assignee,
        due_date=None,
    )


def _uow(
    task: TaskDetail | None, project: ProjectDTO | None, role: Role | None
) -> GetTaskUnitOfWork:
    async def find_project(project_id: uuid.UUID) -> ProjectDTO | None:
        return project

    return fake_uow(
        GetTaskUnitOfWork,
        task_detail=FakeTaskDetail(*([task] if task else [])),
        memberships=FakeMemberships(role),
        find_project=find_project,
    )


def _project(project_id: uuid.UUID) -> ProjectDTO:
    return ProjectDTO(id=project_id, org_id=uuid.uuid4(), key="API", name="Public API")


@pytest.mark.parametrize("role", [Role.VIEWER, Role.CONTRIBUTOR, Role.OWNER])
async def test_every_member_of_the_org_gets_the_task(role: Role) -> None:
    project_id = uuid.uuid4()
    task = _task(project_id)
    uow = _uow(task, _project(project_id), role)

    assert await handler.handle(GetTask(task.id), ACTOR, uow) is task


async def test_returns_the_assignee_as_the_query_gave_it() -> None:
    project_id = uuid.uuid4()
    task = _task(project_id, Assignee(uuid.uuid4(), "Ada Lovelace"))
    uow = _uow(task, _project(project_id), Role.VIEWER)

    found = await handler.handle(GetTask(task.id), ACTOR, uow)

    assert found.assignee == task.assignee


async def test_unknown_task_is_not_found() -> None:
    uow = _uow(None, None, Role.OWNER)

    with pytest.raises(NotFound):
        await handler.handle(GetTask(uuid.uuid4()), ACTOR, uow)


async def test_task_of_a_deleted_project_is_not_found() -> None:
    task = _task(uuid.uuid4())
    uow = _uow(task, None, Role.OWNER)

    with pytest.raises(NotFound):
        await handler.handle(GetTask(task.id), ACTOR, uow)


async def test_task_of_another_org_gets_the_same_not_found_as_an_unknown_one() -> None:
    project_id = uuid.uuid4()
    task = _task(project_id)
    missing = _uow(None, None, None)
    foreign = _uow(task, _project(project_id), None)

    with pytest.raises(NotFound) as unknown:
        await handler.handle(GetTask(task.id), ACTOR, missing)
    with pytest.raises(NotFound) as outsider:
        await handler.handle(GetTask(task.id), ACTOR, foreign)

    assert unknown.value.message == outsider.value.message
