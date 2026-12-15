import uuid
from typing import Any

import pytest

from app.modules.tasks.domain.task import Task, TaskStatus
from app.modules.tasks.features.remove_member import handler
from app.modules.tasks.features.remove_member.handler import RemoveMember
from app.modules.tasks.features.remove_member.unit_of_work import RemoveMemberUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import DomainValidationError, PermissionDenied
from app.shared.domain.permissions import Role
from tests.helpers.authz import authorize_as
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
TEAM_ID = uuid.uuid4()
PROJECT_IDS = [uuid.uuid4()]
MEMBER_ID = uuid.uuid4()


class FakeTasks:
    """The member's open tasks, as `lock_open_assigned_to` would find them."""

    def __init__(self, *tasks: Task) -> None:
        self.tasks = list(tasks)
        self.asked: list[tuple[uuid.UUID, list[uuid.UUID]]] = []
        self.saved: list[Task] = []

    async def lock_open_assigned_to(
        self, assignee_id: uuid.UUID, project_ids: list[uuid.UUID]
    ) -> list[Task]:
        self.asked.append((assignee_id, list(project_ids)))
        return self.tasks

    async def save(self, task: Task) -> None:
        self.saved.append(task)


class Calls:
    """Records the calls made to a unit of work method."""

    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.calls: list[Any] = []

    async def __call__(self, *args: Any, **kwargs: Any) -> None:
        self.calls.append(kwargs or args)
        if self.error is not None:
            raise self.error


def _task(number: int, status: TaskStatus = TaskStatus.TODO) -> Task:
    return Task(
        PROJECT_IDS[0], "API", number, f"T{number}", uuid.uuid4(), status, assignee_id=MEMBER_ID
    )


def _uow(
    tasks: FakeTasks,
    *,
    role: Role | None = Role.OWNER,
    remove: Calls | None = None,
    audit: Calls | None = None,
    events: Calls | None = None,
) -> RemoveMemberUnitOfWork:
    async def list_project_ids(team_id: uuid.UUID) -> list[uuid.UUID]:
        return PROJECT_IDS if team_id == TEAM_ID else []

    return fake_uow(
        RemoveMemberUnitOfWork,
        authorize=authorize_as(role),
        tasks=tasks,
        remove_member=remove or Calls(),
        list_project_ids=list_project_ids,
        record_entry=audit or Calls(),
        enqueue_event=events or Calls(),
    )


async def test_removes_the_member_then_unassigns_their_open_tasks() -> None:
    todo, doing = _task(1), _task(2, TaskStatus.IN_PROGRESS)
    tasks, remove = FakeTasks(todo, doing), Calls()

    count = await handler.handle(
        RemoveMember(TEAM_ID, MEMBER_ID), ACTOR, _uow(tasks, remove=remove)
    )

    assert count == 2
    assert remove.calls == [(TEAM_ID, MEMBER_ID, ACTOR.user_id)]
    assert tasks.asked == [(MEMBER_ID, PROJECT_IDS)]
    assert todo.assignee_id is None and doing.assignee_id is None
    assert tasks.saved == [todo, doing]


async def test_each_unassigned_task_is_audited_and_sent_as_task_updated() -> None:
    task, audit, events = _task(7), Calls(), Calls()

    await handler.handle(
        RemoveMember(TEAM_ID, MEMBER_ID), ACTOR, _uow(FakeTasks(task), audit=audit, events=events)
    )

    changes = {"before": {"assignee_id": str(MEMBER_ID)}, "after": {"assignee_id": None}}
    assert audit.calls == [
        {
            "team_id": TEAM_ID,
            "actor_id": ACTOR.user_id,
            "action": "task.updated",
            "entity_type": "task",
            "entity_id": task.id,
            "changes": {"key": "API-7", **changes},
        }
    ]
    [(team_id, event, payload)] = events.calls
    assert (team_id, event) == (TEAM_ID, "task.updated")
    assert payload["key"] == "API-7"
    assert payload["assignee_id"] is None
    assert payload["changes"] == changes


async def test_a_refused_removal_touches_no_task() -> None:
    tasks = FakeTasks(_task(1))
    remove = Calls(DomainValidationError("last_owner", "A team needs at least one owner."))

    with pytest.raises(DomainValidationError):
        await handler.handle(RemoveMember(TEAM_ID, MEMBER_ID), ACTOR, _uow(tasks, remove=remove))

    assert tasks.asked == [] and tasks.saved == []


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_remove_members(role: Role) -> None:
    tasks, remove = FakeTasks(_task(1)), Calls()

    with pytest.raises(PermissionDenied):
        await handler.handle(
            RemoveMember(TEAM_ID, MEMBER_ID), ACTOR, _uow(tasks, role=role, remove=remove)
        )

    assert remove.calls == [] and tasks.saved == []
