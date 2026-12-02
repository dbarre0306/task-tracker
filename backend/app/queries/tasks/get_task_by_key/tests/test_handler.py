import uuid
from dataclasses import dataclass

import pytest

from app.modules.projects.features.find_project_by_key.local_endpoint import ProjectDTO
from app.modules.tasks.domain.task import Priority, TaskStatus
from app.queries.tasks.get_task_by_key import handler
from app.queries.tasks.get_task_by_key.handler import GetTaskByKey
from app.queries.tasks.get_task_by_key.model import Assignee, TaskDetail
from app.queries.tasks.get_task_by_key.unit_of_work import GetTaskByKeyUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Role
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
ORG_ID = uuid.uuid4()
PROJECT = ProjectDTO(id=uuid.uuid4(), org_id=ORG_ID, key="API", name="Public API")


class FakeTaskDetail:
    def __init__(self, *tasks: TaskDetail) -> None:
        self._tasks = tasks

    async def get_by_number(self, project_id: uuid.UUID, number: int) -> TaskDetail | None:
        return next(
            (t for t in self._tasks if (t.project_id, t.number) == (project_id, number)), None
        )


@dataclass
class FakeMembership:
    role: Role


class FakeMemberships:
    def __init__(self, role: Role | None) -> None:
        self._role = role

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> FakeMembership | None:
        return FakeMembership(self._role) if self._role is not None else None


def _task(number: int = 7, assignee: Assignee | None = None) -> TaskDetail:
    return TaskDetail(
        id=uuid.uuid4(),
        project_id=PROJECT.id,
        number=number,
        key=f"API-{number}",
        title="Fix login",
        description="",
        status=TaskStatus.TODO,
        priority=Priority.MEDIUM,
        reporter_id=uuid.uuid4(),
        assignee=assignee,
        due_date=None,
    )


def _uow(*tasks: TaskDetail, role: Role | None = Role.VIEWER) -> GetTaskByKeyUnitOfWork:
    async def find_project_by_key(org_id: uuid.UUID, key: str) -> ProjectDTO | None:
        return PROJECT if (org_id, key) == (PROJECT.org_id, PROJECT.key) else None

    return fake_uow(
        GetTaskByKeyUnitOfWork,
        task_detail=FakeTaskDetail(*tasks),
        memberships=FakeMemberships(role),
        find_project_by_key=find_project_by_key,
    )


@pytest.mark.parametrize("role", [Role.VIEWER, Role.CONTRIBUTOR, Role.OWNER])
async def test_every_member_finds_the_task_by_its_key(role: Role) -> None:
    task = _task(7)

    found = await handler.handle(
        GetTaskByKey(ORG_ID, "API-7"), ACTOR, _uow(_task(1), task, role=role)
    )

    assert found is task


@pytest.mark.parametrize(
    "key",
    [
        "API-8",  # no such number
        "WEB-7",  # no such project
        "api-7",  # keys are uppercase
        "API-0",
        "API-07",
        "API-7x",
        "API--7",
        "API-",
        "-7",
        "7",
        "API",
        "",
        " API-7",
        "API-99999999999999999999",  # beyond any task number
    ],
)
async def test_unknown_or_malformed_key_is_not_found(key: str) -> None:
    with pytest.raises(NotFound):
        await handler.handle(GetTaskByKey(ORG_ID, key), ACTOR, _uow(_task(7)))


async def test_non_member_gets_not_found_even_for_a_real_key() -> None:
    with pytest.raises(NotFound):
        await handler.handle(GetTaskByKey(ORG_ID, "API-7"), ACTOR, _uow(_task(7), role=None))


async def test_returns_the_assignee_as_the_query_gave_it() -> None:
    task = _task(7, Assignee(uuid.uuid4(), "Ada Lovelace"))

    found = await handler.handle(GetTaskByKey(ORG_ID, "API-7"), ACTOR, _uow(task))

    assert found.assignee == task.assignee
