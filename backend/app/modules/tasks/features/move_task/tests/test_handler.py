import uuid
from collections.abc import Collection, Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.domain.board import Slot
from app.modules.tasks.domain.task import Task, TaskStatus
from app.modules.tasks.features.move_task import handler
from app.modules.tasks.features.move_task.handler import MoveTask
from app.modules.tasks.features.move_task.unit_of_work import MoveTaskUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Role
from tests.helpers.authz import authorize_as
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
PROJECT = ProjectDTO(id=uuid.uuid4(), org_id=uuid.uuid4(), key="API", name="Public API")
TODO, DOING, DONE = TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.DONE
NOW = datetime(2027, 3, 1, 12, tzinfo=UTC)


class FakeTasks:
    """A board in memory. Records the locks taken, in order, into a shared `log`."""

    def __init__(self, *tasks: Task, log: list[str] | None = None) -> None:
        self._tasks = {t.id: t for t in tasks}
        self.log = log if log is not None else []
        self.saved: list[uuid.UUID] = []
        self.neighbour_writes: dict[uuid.UUID, int] = {}

    async def get(self, task_id: uuid.UUID) -> Task | None:
        return self._tasks.get(task_id)

    async def lock(self, task_id: uuid.UUID) -> Task | None:
        self.log.append("task")
        return self._tasks.get(task_id)

    async def lock_columns(
        self, project_id: uuid.UUID, statuses: Collection[TaskStatus], finished_since: datetime
    ) -> dict[TaskStatus, list[Slot]]:
        self.log.append("columns")
        self.finished_since = finished_since
        on_board = [
            t
            for t in sorted(self._tasks.values(), key=lambda t: (t.position, t.number))
            if t.finished_at is None or t.finished_at >= finished_since
        ]
        return {s: [Slot(t.id, t.position) for t in on_board if t.status == s] for s in statuses}

    async def set_positions(self, positions: Mapping[uuid.UUID, int]) -> None:
        self.neighbour_writes.update(positions)
        for task_id, position in positions.items():
            self._tasks[task_id].position = position

    async def save(self, task: Task) -> None:
        task.version += 1
        self.saved.append(task.id)

    def column(self, status: TaskStatus) -> list[str]:
        """The keys in the column, top first."""
        tasks = [t for t in self._tasks.values() if t.status == status]
        return [t.key for t in sorted(tasks, key=lambda t: t.position)]


class Recorder:
    def __init__(self) -> None:
        self.calls: list[Any] = []

    async def __call__(self, *args: Any, **kwargs: Any) -> None:
        self.calls.append(kwargs or args)


def _task(number: int, status: TaskStatus = TODO, position: int | None = None) -> Task:
    return Task(
        PROJECT.id,
        "API",
        number,
        f"Task {number}",
        reporter_id=uuid.uuid4(),
        status=status,
        position=number - 1 if position is None else position,
    )


def _uow(
    repo: FakeTasks,
    *,
    project: ProjectDTO | None = PROJECT,
    role: Role | None = Role.CONTRIBUTOR,
    events: Recorder | None = None,
    audit: Recorder | None = None,
) -> MoveTaskUnitOfWork:
    async def find_project(project_id: uuid.UUID) -> ProjectDTO | None:
        return project

    async def lock_project(project_id: uuid.UUID) -> None:
        repo.log.append("project")

    return fake_uow(
        MoveTaskUnitOfWork,
        tasks=repo,
        authorize=authorize_as(role),
        find_project=find_project,
        lock_project=lock_project,
        enqueue_event=events or Recorder(),
        record_entry=audit or Recorder(),
    )


async def test_reorders_within_a_column_and_only_the_moved_task_is_saved() -> None:
    t1, t2, t3 = _task(1), _task(2), _task(3)
    repo = FakeTasks(t1, t2, t3)

    moved = await handler.handle(MoveTask(t1.id, TODO, 2, NOW), ACTOR, _uow(repo))

    assert moved is t1
    assert repo.column(TODO) == ["API-2", "API-3", "API-1"]
    assert (repo.saved, t1.version, t2.version) == ([t1.id], 2, 1)
    assert repo.neighbour_writes == {t2.id: 0, t3.id: 1}


async def test_moves_to_another_column_closing_the_gap_it_leaves() -> None:
    t1, t2, t3 = _task(1), _task(2), _task(3)
    d1 = _task(4, DOING, position=0)
    repo = FakeTasks(t1, t2, t3, d1)

    await handler.handle(MoveTask(t2.id, DOING, 0, NOW), ACTOR, _uow(repo))

    assert repo.column(TODO) == ["API-1", "API-3"]
    assert repo.column(DOING) == ["API-2", "API-4"]
    assert [t.position for t in (t1, t3)] == [0, 1]
    assert t2.status == DOING


async def test_moving_to_done_stamps_when_and_moving_back_clears_it() -> None:
    t1 = _task(1)
    repo = FakeTasks(t1)

    await handler.handle(MoveTask(t1.id, DONE, 0, NOW), ACTOR, _uow(repo))
    assert t1.finished_at == NOW
    later = NOW + timedelta(hours=1)
    await handler.handle(MoveTask(t1.id, DONE, 0, later), ACTOR, _uow(repo))
    assert t1.finished_at == NOW  # a reorder within Done is not finishing it again
    await handler.handle(MoveTask(t1.id, TODO, 0, later), ACTOR, _uow(repo))
    assert t1.finished_at is None


async def test_columns_hold_only_tasks_on_the_board_two_weeks_back() -> None:
    old = _task(1, DONE, position=0)
    old.finished_at = NOW - timedelta(days=30)
    recent = _task(2, DONE, position=5)
    recent.finished_at = NOW - timedelta(days=1)
    t3 = _task(3)
    repo = FakeTasks(old, recent, t3)

    await handler.handle(MoveTask(t3.id, DONE, 0, NOW), ACTOR, _uow(repo))

    assert repo.finished_since == NOW - timedelta(days=14)
    assert (t3.position, recent.position) == (0, 1)
    assert old.position == 0  # off the board: neither locked nor renumbered


async def test_a_task_that_left_the_board_can_still_be_moved_back_onto_it() -> None:
    old = _task(1, DONE, position=7)
    old.finished_at = NOW - timedelta(days=30)
    t2 = _task(2)
    repo = FakeTasks(old, t2)

    await handler.handle(MoveTask(old.id, TODO, 0, NOW), ACTOR, _uow(repo))

    assert repo.column(TODO) == ["API-1", "API-2"]
    assert old.finished_at is None


async def test_locks_the_project_then_the_task_then_the_columns() -> None:
    t1 = _task(1)
    repo = FakeTasks(t1)

    await handler.handle(MoveTask(t1.id, DONE, 0, NOW), ACTOR, _uow(repo))

    assert repo.log == ["project", "task", "columns"]


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.OWNER])
async def test_contributors_and_owners_may_move(role: Role) -> None:
    t1 = _task(1)

    await handler.handle(MoveTask(t1.id, DONE, 0, NOW), ACTOR, _uow(FakeTasks(t1), role=role))

    assert t1.status == DONE


async def test_viewer_cannot_move_and_nothing_is_locked() -> None:
    t1 = _task(1)
    repo = FakeTasks(t1)

    with pytest.raises(PermissionDenied):
        await handler.handle(MoveTask(t1.id, DONE, 0, NOW), ACTOR, _uow(repo, role=Role.VIEWER))

    assert (t1.status, repo.log) == (TODO, [])


async def test_unknown_foreign_and_orphaned_tasks_are_the_same_not_found() -> None:
    t1 = _task(1)

    with pytest.raises(NotFound) as unknown:
        await handler.handle(MoveTask(uuid.uuid4(), DONE, 0, NOW), ACTOR, _uow(FakeTasks(t1)))
    with pytest.raises(NotFound) as foreign:
        await handler.handle(MoveTask(t1.id, DONE, 0, NOW), ACTOR, _uow(FakeTasks(t1), role=None))
    with pytest.raises(NotFound) as orphaned:
        await handler.handle(
            MoveTask(t1.id, DONE, 0, NOW), ACTOR, _uow(FakeTasks(t1), project=None)
        )

    assert unknown.value.message == foreign.value.message == orphaned.value.message


async def test_a_task_deleted_while_waiting_for_the_lock_is_not_found() -> None:
    t1 = _task(1)
    repo = FakeTasks(t1)

    async def deleted(task_id: uuid.UUID) -> Task | None:
        return None

    repo.lock = deleted  # type: ignore[method-assign]

    with pytest.raises(NotFound):
        await handler.handle(MoveTask(t1.id, DONE, 0, NOW), ACTOR, _uow(repo))


async def test_a_move_to_where_the_task_is_writes_nothing() -> None:
    t1, t2 = _task(1), _task(2)
    repo, events, audit = FakeTasks(t1, t2), Recorder(), Recorder()

    await handler.handle(
        MoveTask(t2.id, TODO, 1, NOW), ACTOR, _uow(repo, events=events, audit=audit)
    )

    assert (repo.saved, repo.neighbour_writes, t2.version) == ([], {}, 1)
    assert (events.calls, audit.calls) == ([], [])


async def test_audits_and_queues_the_status_and_position_change() -> None:
    t1, t2 = _task(1), _task(2)
    events, audit = Recorder(), Recorder()

    await handler.handle(
        MoveTask(t2.id, DONE, 0, NOW), ACTOR, _uow(FakeTasks(t1, t2), events=events, audit=audit)
    )

    changes = {
        "before": {"status": "todo", "position": 1},
        "after": {"status": "done", "position": 0},
    }
    assert audit.calls == [
        {
            "org_id": PROJECT.org_id,
            "actor_id": ACTOR.user_id,
            "action": "task.moved",
            "entity_type": "task",
            "entity_id": t2.id,
            "changes": {"key": "API-2", **changes},
        }
    ]
    [(org_id, event, payload)] = events.calls
    assert (org_id, event) == (PROJECT.org_id, "task.updated")
    assert (payload["key"], payload["status"], payload["position"]) == ("API-2", "done", 0)
    assert (payload["version"], payload["changes"]) == (2, changes)
