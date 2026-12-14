import uuid
from collections.abc import Collection
from datetime import UTC, date, datetime
from typing import Any

import pytest

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.domain.errors import TaskVersionConflict, WipLimitExceeded
from app.modules.tasks.domain.task import Priority, Task, TaskEdits, TaskStatus
from app.modules.tasks.features.update_task import handler
from app.modules.tasks.features.update_task.handler import UpdateTask
from app.modules.tasks.features.update_task.unit_of_work import UpdateTaskUnitOfWork
from app.modules.teams.features.lock_membership.local_endpoint import MembershipDTO
from app.shared.actor import Actor
from app.shared.domain.errors import DomainValidationError, NotFound, PermissionDenied
from app.shared.domain.permissions import Role
from tests.helpers.authz import authorize_as
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
PROJECT = ProjectDTO(id=uuid.uuid4(), team_id=uuid.uuid4(), key="API", name="Public API")
BOB = uuid.uuid4()
NOW = datetime(2027, 3, 1, 12, tzinfo=UTC)


class FakeTasks:
    """Stores tasks in memory; `save` bumps the version as the database mapping does."""

    def __init__(self, *tasks: Task) -> None:
        self._tasks = {t.id: t for t in tasks}
        self.saved: list[uuid.UUID] = []
        self.log: list[str] = []
        self.in_progress: dict[uuid.UUID, int] = {}
        """Each person's tasks in progress elsewhere in the team."""

    async def count_in_progress(
        self, assignee_id: uuid.UUID, project_ids: Collection[uuid.UUID]
    ) -> int:
        assert list(project_ids) == [PROJECT.id]
        return self.in_progress.get(assignee_id, 0)

    async def get(self, task_id: uuid.UUID) -> Task | None:
        return self._tasks.get(task_id)

    async def save(self, task: Task) -> None:
        task.version += 1
        self.saved.append(task.id)

    async def next_position(self, project_id: uuid.UUID, status: TaskStatus) -> int:
        return 4


class FakeTeamRoles:
    def __init__(self, roles: dict[uuid.UUID, Role]) -> None:
        self._roles = roles

    async def get(self, user_id: uuid.UUID, team_id: uuid.UUID) -> Role | None:
        return self._roles.get(user_id) if team_id == PROJECT.team_id else None


class Events:
    def __init__(self) -> None:
        self.queued: list[tuple[uuid.UUID, str, dict[str, Any]]] = []

    async def __call__(self, team_id: uuid.UUID, event: str, payload: dict[str, Any]) -> None:
        self.queued.append((team_id, event, payload))


class FakeAudit:
    def __init__(self) -> None:
        self.entries: list[dict[str, Any]] = []

    async def __call__(self, **entry: Any) -> None:
        self.entries.append(entry)


def _task(version: int = 3) -> Task:
    return Task(PROJECT.id, "API", 7, "Fix login", reporter_id=uuid.uuid4(), version=version)


def _uow(
    *tasks: Task,
    project: ProjectDTO | None = PROJECT,
    role: Role | None = Role.CONTRIBUTOR,
    members: dict[uuid.UUID, Role] | None = None,
    events: Events | None = None,
    audit: FakeAudit | None = None,
    repo: FakeTasks | None = None,
    wip_limits: dict[uuid.UUID, int | None] | None = None,
) -> UpdateTaskUnitOfWork:
    repo = repo or FakeTasks(*tasks)

    async def find_project(project_id: uuid.UUID) -> ProjectDTO | None:
        return project

    async def lock_project(project_id: uuid.UUID) -> None:
        repo.log.append("project")

    async def lock_membership(user_id: uuid.UUID, team_id: uuid.UUID) -> MembershipDTO | None:
        repo.log.append("membership")
        if wip_limits is None or user_id not in wip_limits:
            return None
        return MembershipDTO(
            user_id=user_id, team_id=team_id, role=Role.CONTRIBUTOR, wip_limit=wip_limits[user_id]
        )

    async def list_project_ids(team_id: uuid.UUID) -> list[uuid.UUID]:
        return [PROJECT.id]

    return fake_uow(
        UpdateTaskUnitOfWork,
        tasks=repo,
        team_roles=FakeTeamRoles(members or {}),
        authorize=authorize_as(role),
        find_project=find_project,
        lock_project=lock_project,
        lock_membership=lock_membership,
        list_project_ids=list_project_ids,
        enqueue_event=events or Events(),
        record_entry=audit or FakeAudit(),
    )


def _cmd(task: Task, version: int | None = None, **edits: Any) -> UpdateTask:
    seen = task.version if version is None else version
    return UpdateTask(task.id, seen, TaskEdits(**edits), NOW)


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.OWNER])
async def test_changes_only_the_fields_given_and_bumps_the_version(role: Role) -> None:
    task = _task(version=3)

    updated = await handler.handle(
        _cmd(task, title="Fix logout", status=TaskStatus.IN_PROGRESS),
        ACTOR,
        _uow(task, role=role),
    )

    assert updated is task
    assert (task.title, task.status, task.priority) == (
        "Fix logout",
        TaskStatus.IN_PROGRESS,
        Priority.MEDIUM,
    )
    assert task.version == 4


async def test_a_new_status_puts_the_task_at_the_bottom_of_that_column() -> None:
    task = _task()

    await handler.handle(_cmd(task, status=TaskStatus.IN_PROGRESS), ACTOR, _uow(task))

    assert (task.status, task.position, task.finished_at) == (TaskStatus.IN_PROGRESS, 4, None)


async def test_finishing_gives_no_position_and_stamps_when() -> None:
    task = _task()

    await handler.handle(_cmd(task, status=TaskStatus.DONE), ACTOR, _uow(task))

    assert (task.status, task.position, task.finished_at) == (TaskStatus.DONE, None, NOW)


async def test_reopening_a_finished_task_clears_when_it_was_finished() -> None:
    task = _task()
    task.status, task.finished_at = TaskStatus.DONE, datetime(2027, 1, 1, tzinfo=UTC)

    await handler.handle(_cmd(task, status=TaskStatus.IN_PROGRESS), ACTOR, _uow(task))

    assert task.finished_at is None


async def test_keeping_the_status_keeps_the_position() -> None:
    task = _task()
    task.position = 2

    await handler.handle(_cmd(task, status=TaskStatus.TODO, title="New"), ACTOR, _uow(task))

    assert (task.title, task.position) == ("New", 2)


async def test_clears_the_assignee_and_due_date_when_set_to_none() -> None:
    task = Task(
        PROJECT.id, "API", 7, "Fix", uuid.uuid4(), assignee_id=BOB, due_date=date(2027, 1, 31)
    )

    await handler.handle(_cmd(task, assignee_id=None, due_date=None), ACTOR, _uow(task))

    assert (task.assignee_id, task.due_date) == (None, None)


async def test_a_stale_version_is_refused_with_the_current_task_and_nothing_changes() -> None:
    task, events, audit = _task(version=5), Events(), FakeAudit()

    with pytest.raises(TaskVersionConflict) as conflict:
        await handler.handle(
            _cmd(task, version=4, title="Mine"), ACTOR, _uow(task, events=events, audit=audit)
        )

    assert conflict.value.code == "task_version_conflict"
    assert conflict.value.details is not None
    current = conflict.value.details["task"]
    assert (current["id"], current["title"], current["version"]) == (str(task.id), "Fix login", 5)
    assert (task.title, task.version) == ("Fix login", 5)
    assert (events.queued, audit.entries) == ([], [])


async def test_two_edits_from_the_same_version_one_wins_the_other_conflicts() -> None:
    task = _task(version=1)
    uow = _uow(task)

    await handler.handle(_cmd(task, version=1, title="First"), ACTOR, uow)
    with pytest.raises(TaskVersionConflict):
        await handler.handle(_cmd(task, version=1, title="Second"), ACTOR, uow)

    assert (task.title, task.version) == ("First", 2)


async def test_an_edit_that_changes_nothing_writes_nothing() -> None:
    task, events, audit = _task(version=2), Events(), FakeAudit()
    repo = FakeTasks(task)

    await handler.handle(
        _cmd(task, title="Fix login", priority=Priority.MEDIUM),
        ACTOR,
        _uow(repo=repo, events=events, audit=audit),
    )

    assert (task.version, repo.saved) == (2, [])
    assert (events.queued, audit.entries) == ([], [])


async def test_viewer_cannot_edit_and_the_task_is_untouched() -> None:
    task = _task()

    with pytest.raises(PermissionDenied):
        await handler.handle(_cmd(task, title="Mine"), ACTOR, _uow(task, role=Role.VIEWER))

    assert task.title == "Fix login"


async def test_permission_is_checked_before_the_version_so_outsiders_learn_nothing() -> None:
    task = _task(version=5)

    with pytest.raises(NotFound):
        await handler.handle(_cmd(task, version=1, title="x"), ACTOR, _uow(task, role=None))


async def test_unknown_task_and_task_of_a_deleted_project_are_not_found() -> None:
    task = _task()

    with pytest.raises(NotFound) as unknown:
        await handler.handle(
            UpdateTask(uuid.uuid4(), 1, TaskEdits(title="x"), NOW), ACTOR, _uow(task)
        )
    with pytest.raises(NotFound) as no_project:
        await handler.handle(_cmd(task, title="x"), ACTOR, _uow(task, project=None))

    assert unknown.value.message == no_project.value.message
    assert task.title == "Fix login"


@pytest.mark.parametrize("assignee_role", [Role.VIEWER, None])
async def test_refuses_a_new_assignee_who_cannot_work_on_tasks(assignee_role: Role | None) -> None:
    task = _task()
    members = {BOB: assignee_role} if assignee_role else {}

    with pytest.raises(DomainValidationError) as refused:
        await handler.handle(_cmd(task, assignee_id=BOB), ACTOR, _uow(task, members=members))

    assert refused.value.code == "invalid_assignee"
    assert task.assignee_id is None


async def test_assigns_a_contributor() -> None:
    task = _task()

    await handler.handle(
        _cmd(task, assignee_id=BOB), ACTOR, _uow(task, members={BOB: Role.CONTRIBUTOR})
    )

    assert task.assignee_id == BOB


async def test_keeps_an_assignee_who_has_since_become_a_viewer() -> None:
    task = _task()
    task.assignee_id = BOB

    await handler.handle(
        _cmd(task, assignee_id=BOB, title="Renamed"), ACTOR, _uow(task, members={BOB: Role.VIEWER})
    )

    assert (task.assignee_id, task.title) == (BOB, "Renamed")


async def test_audits_the_before_and_after_of_the_changed_fields_only() -> None:
    task, audit = _task(), FakeAudit()

    await handler.handle(
        _cmd(task, title="Fix logout", priority=Priority.MEDIUM, due_date=date(2027, 1, 31)),
        ACTOR,
        _uow(task, audit=audit),
    )

    assert audit.entries == [
        {
            "team_id": PROJECT.team_id,
            "actor_id": ACTOR.user_id,
            "action": "task.updated",
            "entity_type": "task",
            "entity_id": task.id,
            "changes": {
                "key": "API-7",
                "before": {"title": "Fix login", "due_date": None},
                "after": {"title": "Fix logout", "due_date": "2027-01-31"},
            },
        }
    ]


async def test_queues_a_task_updated_event_with_the_new_task_and_its_changes() -> None:
    task, events = _task(version=1), Events()

    await handler.handle(_cmd(task, status=TaskStatus.DONE), ACTOR, _uow(task, events=events))

    [(team_id, event, payload)] = events.queued
    assert (team_id, event) == (PROJECT.team_id, "task.updated")
    assert (payload["key"], payload["status"], payload["version"]) == ("API-7", "done", 2)
    assert payload["changes"] == {"before": {"status": "todo"}, "after": {"status": "done"}}


DOING = TaskStatus.IN_PROGRESS


async def test_starting_work_below_the_limit_locks_project_then_membership() -> None:
    task = _task()
    task.assignee_id = BOB
    repo = FakeTasks(task)
    repo.in_progress[BOB] = 2

    await handler.handle(_cmd(task, status=DOING), ACTOR, _uow(repo=repo, wip_limits={BOB: 3}))

    assert (task.status, repo.log) == (DOING, ["project", "membership"])


async def test_starting_work_at_the_limit_is_refused_and_nothing_changes() -> None:
    task = _task(version=3)
    task.assignee_id = BOB
    repo, events, audit = FakeTasks(task), Events(), FakeAudit()
    repo.in_progress[BOB] = 3

    with pytest.raises(WipLimitExceeded) as exc:
        await handler.handle(
            _cmd(task, status=DOING, title="Started"),
            ACTOR,
            _uow(repo=repo, wip_limits={BOB: 3}, events=events, audit=audit),
        )

    assert exc.value.code == "wip_limit_exceeded"
    assert (task.status, task.title, task.version) == (TaskStatus.TODO, "Fix login", 3)
    assert (repo.saved, events.queued, audit.entries) == ([], [], [])


async def test_handing_work_in_progress_to_someone_at_their_limit_is_refused() -> None:
    task = _task()
    task.status = DOING
    repo = FakeTasks(task)
    repo.in_progress[BOB] = 1

    with pytest.raises(WipLimitExceeded):
        await handler.handle(
            _cmd(task, assignee_id=BOB),
            ACTOR,
            _uow(repo=repo, members={BOB: Role.CONTRIBUTOR}, wip_limits={BOB: 1}),
        )

    assert task.assignee_id is None


async def test_assigning_and_starting_at_once_checks_the_new_assignee() -> None:
    task = _task()
    repo = FakeTasks(task)
    repo.in_progress[BOB] = 2

    with pytest.raises(WipLimitExceeded):
        await handler.handle(
            _cmd(task, assignee_id=BOB, status=DOING),
            ACTOR,
            _uow(repo=repo, members={BOB: Role.CONTRIBUTOR}, wip_limits={BOB: 2}),
        )


@pytest.mark.parametrize("limit", [None, "not a member"])
async def test_no_limit_or_a_former_member_lets_work_start(limit: object) -> None:
    task = _task()
    task.assignee_id = BOB
    repo = FakeTasks(task)
    repo.in_progress[BOB] = 50
    wip_limits: dict[uuid.UUID, int | None] = {BOB: None} if limit is None else {}

    await handler.handle(_cmd(task, status=DOING), ACTOR, _uow(repo=repo, wip_limits=wip_limits))

    assert task.status == DOING


async def test_a_new_assignee_takes_the_project_lock_and_other_edits_take_none() -> None:
    task = _task()
    repo = FakeTasks(task)
    uow = _uow(repo=repo, members={BOB: Role.CONTRIBUTOR}, wip_limits={BOB: 0})

    await handler.handle(_cmd(task, title="Renamed"), ACTOR, uow)
    assert repo.log == []
    await handler.handle(_cmd(task, assignee_id=BOB), ACTOR, uow)  # to-do: no work starts
    assert repo.log == ["project"]
