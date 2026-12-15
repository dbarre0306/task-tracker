import uuid
from typing import Any

import pytest

from app.modules.tasks.domain.task import Task, TaskStatus
from app.modules.tasks.features.change_member_role import handler
from app.modules.tasks.features.change_member_role.handler import ChangeMemberRole
from app.modules.tasks.features.change_member_role.unit_of_work import ChangeMemberRoleUnitOfWork
from app.modules.teams.features.change_member_role.local_endpoint import RoleChangeDTO
from app.shared.actor import Actor
from app.shared.domain.errors import PermissionDenied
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
        self.saved: list[Task] = []

    async def lock_open_assigned_to(
        self, assignee_id: uuid.UUID, project_ids: list[uuid.UUID]
    ) -> list[Task]:
        assert (assignee_id, list(project_ids)) == (MEMBER_ID, PROJECT_IDS)
        return self.tasks

    async def save(self, task: Task) -> None:
        self.saved.append(task)


class Calls:
    """Records the keyword arguments of each call to a unit of work method."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def __call__(self, *args: Any, **kwargs: Any) -> None:
        self.calls.append(kwargs or {"args": args})


class FakeRoles:
    """Stands in for the teams module's `change_member_role`: the member had `previous`."""

    def __init__(self, previous: Role = Role.CONTRIBUTOR) -> None:
        self.previous = previous
        self.calls: list[tuple[uuid.UUID, uuid.UUID, Role, uuid.UUID]] = []

    async def __call__(
        self, team_id: uuid.UUID, user_id: uuid.UUID, role: Role, actor_id: uuid.UUID
    ) -> RoleChangeDTO:
        self.calls.append((team_id, user_id, role, actor_id))
        return RoleChangeDTO(
            user_id=user_id,
            email="ann@x.com",
            full_name="Ann",
            role=role,
            previous_role=self.previous,
            wip_limit=None,
        )


def _task(number: int, status: TaskStatus = TaskStatus.TODO) -> Task:
    return Task(
        PROJECT_IDS[0], "API", number, f"T{number}", uuid.uuid4(), status, assignee_id=MEMBER_ID
    )


def _uow(
    tasks: FakeTasks,
    *,
    role: Role = Role.OWNER,
    roles: FakeRoles | None = None,
    audit: Calls | None = None,
    events: Calls | None = None,
) -> ChangeMemberRoleUnitOfWork:
    async def list_project_ids(team_id: uuid.UUID) -> list[uuid.UUID]:
        return PROJECT_IDS if team_id == TEAM_ID else []

    return fake_uow(
        ChangeMemberRoleUnitOfWork,
        authorize=authorize_as(role),
        tasks=tasks,
        change_member_role=roles or FakeRoles(),
        list_project_ids=list_project_ids,
        record_entry=audit or Calls(),
        enqueue_event=events or Calls(),
    )


async def test_making_someone_a_viewer_unassigns_their_open_tasks() -> None:
    todo, doing = _task(1), _task(2, TaskStatus.IN_PROGRESS)
    tasks, roles, audit, events = FakeTasks(todo, doing), FakeRoles(), Calls(), Calls()
    uow = _uow(tasks, roles=roles, audit=audit, events=events)

    changed = await handler.handle(ChangeMemberRole(TEAM_ID, MEMBER_ID, Role.VIEWER), ACTOR, uow)

    assert roles.calls == [(TEAM_ID, MEMBER_ID, Role.VIEWER, ACTOR.user_id)]
    assert changed.member.role == Role.VIEWER
    assert changed.unassigned_tasks == 2
    assert todo.assignee_id is None and doing.assignee_id is None
    assert tasks.saved == [todo, doing]
    assert [e["changes"]["key"] for e in audit.calls] == ["API-1", "API-2"]
    assert [e["args"][1] for e in events.calls] == ["task.updated", "task.updated"]


@pytest.mark.parametrize("role", [Role.OWNER, Role.CONTRIBUTOR])
async def test_a_role_that_works_on_tasks_keeps_them(role: Role) -> None:
    task = _task(1)
    tasks = FakeTasks(task)

    changed = await handler.handle(
        ChangeMemberRole(TEAM_ID, MEMBER_ID, role), ACTOR, _uow(tasks, roles=FakeRoles(Role.VIEWER))
    )

    assert changed.unassigned_tasks == 0
    assert task.assignee_id == MEMBER_ID
    assert tasks.saved == []


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_change_roles(role: Role) -> None:
    tasks, roles = FakeTasks(_task(1)), FakeRoles()

    with pytest.raises(PermissionDenied):
        await handler.handle(
            ChangeMemberRole(TEAM_ID, MEMBER_ID, Role.VIEWER),
            ACTOR,
            _uow(tasks, role=role, roles=roles),
        )

    assert roles.calls == [] and tasks.saved == []
