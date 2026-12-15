import uuid
from datetime import date
from typing import Any

import pytest

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.domain.task import Priority, Task, TaskStatus
from app.modules.tasks.features.create_task import handler
from app.modules.tasks.features.create_task.handler import CreateTask
from app.modules.tasks.features.create_task.unit_of_work import CreateTaskUnitOfWork
from app.modules.teams.features.lock_membership.local_endpoint import MembershipDTO
from app.shared.actor import Actor
from app.shared.domain.errors import DomainValidationError, NotFound, PermissionDenied
from app.shared.domain.permissions import Role
from tests.helpers.authz import authorize_as
from tests.helpers.uow import fake_uow


class FakeTasks:
    def __init__(self) -> None:
        self.added: list[Task] = []

    async def add(self, task: Task) -> None:
        self.added.append(task)

    async def next_position(self, project_id: uuid.UUID, status: TaskStatus) -> int:
        return sum(1 for t in self.added if t.status == status)


class FakeLockMembership:
    """Stands in for `lock_membership`: records whom it locked, after the project or not."""

    def __init__(self, role: Role | None, others: dict[uuid.UUID, Role | None] | None = None):
        """`role` is everyone's role unless `others` gives a user their own (None: not a member)."""
        self._role = role
        self._others = others or {}
        self.log: list[str] = []

    async def __call__(self, user_id: uuid.UUID, team_id: uuid.UUID) -> MembershipDTO | None:
        self.log.append("membership")
        role = self._others.get(user_id, self._role)
        if role is None:
            return None
        return MembershipDTO(user_id=user_id, team_id=team_id, role=role, wip_limit=None)


class Events:
    """Records the webhook events a handler queues: (team id, event name, payload)."""

    def __init__(self) -> None:
        self.queued: list[tuple[uuid.UUID, str, dict[str, Any]]] = []

    async def __call__(self, team_id: uuid.UUID, event: str, payload: dict[str, Any]) -> None:
        self.queued.append((team_id, event, payload))


class FakeAudit:
    def __init__(self) -> None:
        self.entries: list[dict[str, Any]] = []

    async def __call__(self, **entry: Any) -> None:
        self.entries.append(entry)


def _project(project_id: uuid.UUID) -> ProjectDTO:
    return ProjectDTO(id=project_id, team_id=uuid.uuid4(), key="API", name="Public API")


def _uow(
    tasks: FakeTasks,
    project: ProjectDTO | None,
    role: Role | None,
    others: dict[uuid.UUID, Role | None] | None = None,
    number: int = 1,
    events: Events | None = None,
    audit: FakeAudit | None = None,
) -> CreateTaskUnitOfWork:
    async def find_project(project_id: uuid.UUID) -> ProjectDTO | None:
        return project

    lock_membership = FakeLockMembership(role, others)

    async def allocate_task_number(project_id: uuid.UUID) -> int:
        lock_membership.log.append("project")
        return number

    return fake_uow(
        CreateTaskUnitOfWork,
        tasks=tasks,
        authorize=authorize_as(role),
        lock_membership=lock_membership,
        find_project=find_project,
        allocate_task_number=allocate_task_number,
        enqueue_event=events or Events(),
        record_entry=audit or FakeAudit(),
    )


async def test_creates_a_default_task_in_the_project() -> None:
    project_id, actor, tasks = uuid.uuid4(), Actor(uuid.uuid4()), FakeTasks()
    uow = _uow(tasks, _project(project_id), Role.CONTRIBUTOR, number=7)

    task = await handler.handle(CreateTask(project_id, "Fix login"), actor, uow)

    assert tasks.added == [task]
    assert (task.project_id, task.number, task.title) == (project_id, 7, "Fix login")
    assert task.key == "API-7"
    assert task.reporter_id == actor.user_id
    assert (task.status, task.priority) == (TaskStatus.TODO, Priority.MEDIUM)
    assert (task.description, task.assignee_id, task.due_date) == ("", None, None)


async def test_each_new_task_goes_to_the_bottom_of_the_to_do_column() -> None:
    project_id, actor, tasks = uuid.uuid4(), Actor(uuid.uuid4()), FakeTasks()
    uow = _uow(tasks, _project(project_id), Role.CONTRIBUTOR)

    for title in ("A", "B", "C"):
        await handler.handle(CreateTask(project_id, title), actor, uow)

    assert [t.position for t in tasks.added] == [0, 1, 2]


async def test_creates_a_task_with_the_optional_details() -> None:
    project_id, actor, tasks = uuid.uuid4(), Actor(uuid.uuid4()), FakeTasks()
    assignee_id = uuid.uuid4()
    uow = _uow(tasks, _project(project_id), Role.CONTRIBUTOR)
    cmd = CreateTask(
        project_id,
        "Fix login",
        description="Users get a 500",
        priority=Priority.URGENT,
        assignee_id=assignee_id,
        due_date=date(2027, 1, 31),
    )

    task = await handler.handle(cmd, actor, uow)

    assert task.description == "Users get a 500"
    assert task.priority == Priority.URGENT
    assert task.assignee_id == assignee_id
    assert task.due_date == date(2027, 1, 31)


@pytest.mark.parametrize("assignee_role", [None, Role.VIEWER])
async def test_assignee_who_cannot_work_on_tasks_is_rejected_and_nothing_is_created(
    assignee_role: Role | None,
) -> None:
    project_id, tasks, assignee = uuid.uuid4(), FakeTasks(), uuid.uuid4()
    uow = _uow(tasks, _project(project_id), Role.CONTRIBUTOR, {assignee: assignee_role})

    with pytest.raises(DomainValidationError) as rejected:
        await handler.handle(
            CreateTask(project_id, "x", assignee_id=assignee), Actor(uuid.uuid4()), uow
        )

    assert rejected.value.code == "invalid_assignee"
    assert tasks.added == []


@pytest.mark.parametrize("assignee_role", [Role.CONTRIBUTOR, Role.OWNER])
async def test_contributor_or_owner_can_be_assigned(assignee_role: Role) -> None:
    project_id, tasks, assignee = uuid.uuid4(), FakeTasks(), uuid.uuid4()
    uow = _uow(tasks, _project(project_id), Role.CONTRIBUTOR, {assignee: assignee_role})

    task = await handler.handle(
        CreateTask(project_id, "x", assignee_id=assignee), Actor(uuid.uuid4()), uow
    )

    assert task.assignee_id == assignee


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


async def test_queues_a_task_created_event_for_the_projects_team() -> None:
    project_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    project, events = _project(project_id), Events()
    uow = _uow(FakeTasks(), project, Role.CONTRIBUTOR, number=7, events=events)

    task = await handler.handle(
        CreateTask(project_id, "Fix login", due_date=date(2026, 12, 24)), actor, uow
    )

    assert events.queued == [
        (
            project.team_id,
            "task.created",
            {
                "id": str(task.id),
                "key": "API-7",
                "project_id": str(project_id),
                "title": "Fix login",
                "description": "",
                "status": "todo",
                "priority": "medium",
                "reporter_id": str(actor.user_id),
                "assignee_id": None,
                "due_date": "2026-12-24",
            },
        )
    ]


async def test_queues_no_event_when_the_task_is_refused() -> None:
    project_id, events = uuid.uuid4(), Events()
    uow = _uow(FakeTasks(), _project(project_id), Role.VIEWER, events=events)

    with pytest.raises(PermissionDenied):
        await handler.handle(CreateTask(project_id, "Fix login"), Actor(uuid.uuid4()), uow)

    assert events.queued == []


async def test_records_who_created_which_task_with_its_details() -> None:
    project_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    project, audit = _project(project_id), FakeAudit()
    uow = _uow(FakeTasks(), project, Role.CONTRIBUTOR, number=7, audit=audit)

    task = await handler.handle(CreateTask(project_id, "Fix login"), actor, uow)

    [entry] = audit.entries
    assert {k: v for k, v in entry.items() if k != "changes"} == {
        "team_id": project.team_id,
        "actor_id": actor.user_id,
        "action": "task.created",
        "entity_type": "task",
        "entity_id": task.id,
    }
    assert entry["changes"]["after"]["key"] == "API-7"
    assert entry["changes"]["after"]["title"] == "Fix login"


async def test_records_no_audit_entry_when_the_task_is_refused() -> None:
    project_id, audit = uuid.uuid4(), FakeAudit()
    uow = _uow(FakeTasks(), _project(project_id), Role.VIEWER, audit=audit)

    with pytest.raises(PermissionDenied):
        await handler.handle(CreateTask(project_id, "Fix login"), Actor(uuid.uuid4()), uow)

    assert audit.entries == []


async def test_the_assignee_is_checked_under_their_membership_lock_after_the_project() -> None:
    project_id, bob = uuid.uuid4(), uuid.uuid4()
    uow = _uow(FakeTasks(), _project(project_id), Role.CONTRIBUTOR)

    await handler.handle(CreateTask(project_id, "Fix", assignee_id=bob), Actor(uuid.uuid4()), uow)

    assert uow.lock_membership.log == ["project", "membership"]  # type: ignore[attr-defined]
