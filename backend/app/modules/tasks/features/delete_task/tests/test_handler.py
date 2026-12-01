import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import pytest

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.domain.task import Task
from app.modules.tasks.features.delete_task import handler
from app.modules.tasks.features.delete_task.handler import DeleteTask
from app.modules.tasks.features.delete_task.unit_of_work import DeleteTaskUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Role
from tests.helpers.uow import fake_uow

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
ACTOR = Actor(uuid.uuid4())
PROJECT = ProjectDTO(id=uuid.uuid4(), org_id=uuid.uuid4(), key="API", name="Public API")


class FakeTasks:
    def __init__(self, *tasks: Task) -> None:
        self._tasks = {t.id: t for t in tasks}

    async def get(self, task_id: uuid.UUID) -> Task | None:
        return self._tasks.get(task_id)


@dataclass
class FakeMembership:
    role: Role


class FakeMemberships:
    def __init__(self, role: Role | None) -> None:
        self._role = role

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> FakeMembership | None:
        return FakeMembership(self._role) if self._role is not None else None


class Events:
    """Records the webhook events a handler queues: (org id, event name, payload)."""

    def __init__(self) -> None:
        self.queued: list[tuple[uuid.UUID, str, dict[str, Any]]] = []

    async def __call__(self, org_id: uuid.UUID, event: str, payload: dict[str, Any]) -> None:
        self.queued.append((org_id, event, payload))


class FakeAudit:
    def __init__(self) -> None:
        self.entries: list[dict[str, Any]] = []

    async def __call__(self, **entry: Any) -> None:
        self.entries.append(entry)


def _task(number: int = 1) -> Task:
    return Task(PROJECT.id, "API", number, "Fix login", reporter_id=uuid.uuid4())


def _uow(
    *tasks: Task,
    project: ProjectDTO | None = PROJECT,
    role: Role | None = Role.CONTRIBUTOR,
    events: Events | None = None,
    audit: FakeAudit | None = None,
) -> DeleteTaskUnitOfWork:
    async def find_project(project_id: uuid.UUID) -> ProjectDTO | None:
        return project

    return fake_uow(
        DeleteTaskUnitOfWork,
        tasks=FakeTasks(*tasks),
        memberships=FakeMemberships(role),
        find_project=find_project,
        enqueue_event=events or Events(),
        record_entry=audit or FakeAudit(),
    )


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.OWNER])
async def test_contributor_and_owner_hide_the_task_and_leave_the_others(role: Role) -> None:
    doomed, kept = _task(1), _task(2)

    await handler.handle(DeleteTask(doomed.id, NOW), ACTOR, _uow(doomed, kept, role=role))

    assert doomed.deleted_at == NOW
    assert kept.deleted_at is None


async def test_viewer_cannot_delete_and_the_task_is_untouched() -> None:
    task = _task()

    with pytest.raises(PermissionDenied):
        await handler.handle(DeleteTask(task.id, NOW), ACTOR, _uow(task, role=Role.VIEWER))

    assert task.deleted_at is None


async def test_unknown_task_is_not_found() -> None:
    with pytest.raises(NotFound):
        await handler.handle(DeleteTask(uuid.uuid4(), NOW), ACTOR, _uow(_task()))


async def test_task_of_a_deleted_project_is_not_found_and_stays_as_it_was() -> None:
    task = _task()

    with pytest.raises(NotFound):
        await handler.handle(DeleteTask(task.id, NOW), ACTOR, _uow(task, project=None))

    assert task.deleted_at is None


async def test_non_member_gets_the_same_not_found_as_an_unknown_task() -> None:
    task = _task()

    with pytest.raises(NotFound) as unknown:
        await handler.handle(DeleteTask(uuid.uuid4(), NOW), ACTOR, _uow(task, role=None))
    with pytest.raises(NotFound) as outsider:
        await handler.handle(DeleteTask(task.id, NOW), ACTOR, _uow(task, role=None))

    assert unknown.value.message == outsider.value.message
    assert task.deleted_at is None


async def test_queues_a_task_deleted_event_for_the_projects_org() -> None:
    task, events = _task(7), Events()

    await handler.handle(DeleteTask(task.id, NOW), ACTOR, _uow(task, events=events))

    assert events.queued == [
        (
            PROJECT.org_id,
            "task.deleted",
            {
                "id": str(task.id),
                "key": "API-7",
                "project_id": str(PROJECT.id),
                "deleted_at": NOW.isoformat(),
            },
        )
    ]


async def test_queues_no_event_when_the_delete_is_refused() -> None:
    task, events = _task(), Events()

    with pytest.raises(PermissionDenied):
        await handler.handle(
            DeleteTask(task.id, NOW), ACTOR, _uow(task, role=Role.VIEWER, events=events)
        )

    assert events.queued == []


async def test_records_who_deleted_which_task() -> None:
    task, audit = _task(7), FakeAudit()

    await handler.handle(DeleteTask(task.id, NOW), ACTOR, _uow(task, audit=audit))

    assert audit.entries == [
        {
            "org_id": PROJECT.org_id,
            "actor_id": ACTOR.user_id,
            "action": "task.deleted",
            "entity_type": "task",
            "entity_id": task.id,
            "changes": {"before": {"key": "API-7", "title": "Fix login"}},
        }
    ]


async def test_records_no_audit_entry_when_the_delete_is_refused() -> None:
    task, audit = _task(), FakeAudit()

    with pytest.raises(PermissionDenied):
        await handler.handle(
            DeleteTask(task.id, NOW), ACTOR, _uow(task, role=Role.VIEWER, audit=audit)
        )

    assert audit.entries == []
