import uuid
from datetime import UTC, datetime

import pytest

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.domain.task import Priority, Task, TaskStatus
from app.modules.tasks.features.create_sample_tasks.handler import (
    CreateSampleTasks,
    SampleTask,
    handle,
)
from app.modules.tasks.features.create_sample_tasks.unit_of_work import (
    CreateSampleTasksUnitOfWork,
)
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
PROJECT = ProjectDTO(id=uuid.uuid4(), team_id=uuid.uuid4(), key="GSN", name="Ground")
FINISHED = datetime(2026, 12, 1, tzinfo=UTC)


class FakeTasks:
    def __init__(self, first_positions: dict[TaskStatus, int] | None = None) -> None:
        self.added: list[Task] = []
        self._first = first_positions or {}

    async def add(self, task: Task) -> None:
        self.added.append(task)

    async def next_position(self, project_id: uuid.UUID, status: TaskStatus) -> int:
        return self._first.get(status, 0)


def _uow(tasks: FakeTasks, project: ProjectDTO | None = PROJECT) -> CreateSampleTasksUnitOfWork:
    numbers = iter(range(1, 100))

    async def allocate_task_number(project_id: uuid.UUID) -> int:
        return next(numbers)

    async def find_project(project_id: uuid.UUID) -> ProjectDTO | None:
        return project

    return fake_uow(
        CreateSampleTasksUnitOfWork,
        tasks=tasks,
        allocate_task_number=allocate_task_number,
        find_project=find_project,
    )


def _sample(title: str, status: TaskStatus) -> SampleTask:
    return SampleTask(
        title=title,
        description="",
        status=status,
        priority=Priority.HIGH,
        reporter_id=ACTOR.user_id,
        assignee_id=None,
        due_date=None,
        finished_at=FINISHED if status.is_finished else None,
    )


async def test_tasks_keep_their_status_and_open_ones_stack_in_their_column(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stub_authorize(monkeypatch)
    tasks = FakeTasks({TaskStatus.TODO: 4})
    samples = [
        _sample("a", TaskStatus.TODO),
        _sample("b", TaskStatus.DONE),
        _sample("c", TaskStatus.IN_PROGRESS),
        _sample("d", TaskStatus.TODO),
    ]

    count = await handle(CreateSampleTasks(PROJECT.id, samples), ACTOR, _uow(tasks))

    assert count == 4
    got = [(t.key, t.title, t.status, t.position, t.finished_at) for t in tasks.added]
    assert got == [
        ("GSN-1", "a", TaskStatus.TODO, 4, None),
        ("GSN-2", "b", TaskStatus.DONE, None, FINISHED),
        ("GSN-3", "c", TaskStatus.IN_PROGRESS, 0, None),
        ("GSN-4", "d", TaskStatus.TODO, 5, None),
    ]


async def test_actor_must_be_allowed_to_write_tasks(monkeypatch: pytest.MonkeyPatch) -> None:
    spy = stub_authorize(monkeypatch, PermissionDenied())
    tasks = FakeTasks()

    with pytest.raises(PermissionDenied):
        await handle(
            CreateSampleTasks(PROJECT.id, [_sample("a", TaskStatus.TODO)]), ACTOR, _uow(tasks)
        )

    assert spy.calls == [(ACTOR, Action.TASK_WRITE, PROJECT.team_id)]
    assert tasks.added == []


async def test_missing_project_is_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)

    with pytest.raises(NotFound):
        await handle(CreateSampleTasks(uuid.uuid4(), []), ACTOR, _uow(FakeTasks(), project=None))
