import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tags.features.find_tags.local_endpoint import TagDTO
from app.modules.tasks.domain.errors import InactiveTagsAdded, UnknownTags
from app.modules.tasks.domain.task import Task
from app.modules.tasks.features.set_task_tags import handler
from app.modules.tasks.features.set_task_tags.handler import SetTaskTags
from app.modules.tasks.features.set_task_tags.unit_of_work import SetTaskTagsUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
NOW = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
TEAM = uuid.uuid4()


class FakeTasks:
    def __init__(self, task: Task, tag_ids: frozenset[uuid.UUID] = frozenset()) -> None:
        self.task = task
        self.tags = tag_ids
        self.locked: list[uuid.UUID] = []
        self.saved: list[Task] = []

    async def get(self, task_id: uuid.UUID) -> Task | None:
        return self.task if task_id == self.task.id else None

    async def lock(self, task_id: uuid.UUID) -> Task | None:
        self.locked.append(task_id)
        return await self.get(task_id)

    async def tag_ids(self, task_id: uuid.UUID) -> frozenset[uuid.UUID]:
        return self.tags

    async def replace_tags(self, task_id: uuid.UUID, tag_ids: frozenset[uuid.UUID]) -> None:
        self.tags = tag_ids

    async def save(self, task: Task) -> None:
        self.saved.append(task)


class Recorder:
    def __init__(self) -> None:
        self.calls: list[Any] = []

    async def __call__(self, *args: Any, **kwargs: Any) -> None:
        self.calls.append(kwargs or args)


def _task() -> Task:
    return Task(uuid.uuid4(), "API", 1, "Fix", reporter_id=uuid.uuid4())


def _tag(*, active: bool = True) -> TagDTO:
    return TagDTO(id=uuid.uuid4(), team_id=TEAM, name="t", is_active=active)


def _uow(
    task: Task, tags: list[TagDTO], current: frozenset[uuid.UUID] = frozenset()
) -> tuple[FakeTasks, Recorder, Recorder, SetTaskTagsUnitOfWork]:
    tasks, audit, events = FakeTasks(task, current), Recorder(), Recorder()

    async def find_project(project_id: uuid.UUID) -> ProjectDTO:
        return ProjectDTO(id=project_id, team_id=TEAM, key="API", name="Public API")

    async def find_tags(team_id: uuid.UUID, tag_ids: frozenset[uuid.UUID]) -> list[TagDTO]:
        assert team_id == TEAM
        return [t for t in tags if t.id in tag_ids]

    uow = fake_uow(
        SetTaskTagsUnitOfWork,
        tasks=tasks,
        find_project=find_project,
        find_tags=find_tags,
        record_entry=audit,
        enqueue_event=events,
    )
    return tasks, audit, events, uow


async def test_replaces_the_tags_bumps_the_task_and_audits_and_queues_the_change(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    spy = stub_authorize(monkeypatch)
    task, keep, drop, add = _task(), _tag(), _tag(), _tag()
    tasks, audit, events, uow = _uow(task, [keep, drop, add], frozenset({keep.id, drop.id}))

    result = await handler.handle(
        SetTaskTags(task.id, frozenset({keep.id, add.id}), NOW), ACTOR, uow
    )

    assert spy.calls == [(ACTOR, Action.TASK_WRITE, TEAM)]
    assert tasks.locked == [task.id]
    assert tasks.tags == result.tag_ids == {keep.id, add.id}
    assert (tasks.saved, task.updated_at) == ([task], NOW)
    [entry] = audit.calls
    assert (entry["action"], entry["entity_id"]) == ("task.updated", task.id)
    assert entry["changes"] == {
        "key": "API-1",
        "before": {"tag_ids": sorted(str(i) for i in (keep.id, drop.id))},
        "after": {"tag_ids": sorted(str(i) for i in (keep.id, add.id))},
    }
    [(team_id, event, payload)] = events.calls
    assert (team_id, event) == (TEAM, "task.updated")
    assert payload["tag_ids"] == sorted(str(i) for i in (keep.id, add.id))
    assert payload["changes"] == {k: v for k, v in entry["changes"].items() if k != "key"}


async def test_the_same_set_changes_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)
    task, tag = _task(), _tag()
    tasks, audit, events, uow = _uow(task, [tag], frozenset({tag.id}))

    result = await handler.handle(SetTaskTags(task.id, frozenset({tag.id}), NOW), ACTOR, uow)

    assert result.tag_ids == {tag.id}
    assert (tasks.saved, audit.calls, events.calls) == ([], [], [])


async def test_a_tag_outside_the_team_refuses_the_whole_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stub_authorize(monkeypatch)
    task, tag, stranger = _task(), _tag(), uuid.uuid4()
    tasks, audit, _, uow = _uow(task, [tag])

    with pytest.raises(UnknownTags) as raised:
        await handler.handle(SetTaskTags(task.id, frozenset({tag.id, stranger}), NOW), ACTOR, uow)

    assert raised.value.details == {"tag_ids": [str(stranger)]}
    assert (tasks.tags, tasks.saved, audit.calls) == (frozenset(), [], [])


async def test_an_inactive_tag_can_stay_but_not_be_added(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)
    task, kept, new = _task(), _tag(active=False), _tag(active=False)
    tasks, _, _, uow = _uow(task, [kept, new], frozenset({kept.id}))

    with pytest.raises(InactiveTagsAdded) as raised:
        await handler.handle(SetTaskTags(task.id, frozenset({kept.id, new.id}), NOW), ACTOR, uow)
    assert raised.value.details == {"tag_ids": [str(new.id)]}

    result = await handler.handle(SetTaskTags(task.id, frozenset({kept.id}), NOW), ACTOR, uow)
    assert result.tag_ids == {kept.id}


async def test_a_missing_task_is_not_found_before_authorizing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    spy = stub_authorize(monkeypatch)
    _, _, _, uow = _uow(_task(), [])

    with pytest.raises(NotFound):
        await handler.handle(SetTaskTags(uuid.uuid4(), frozenset(), NOW), ACTOR, uow)

    assert spy.calls == []


async def test_a_refused_actor_locks_and_changes_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch, PermissionDenied())
    task, tag = _task(), _tag()
    tasks, _, _, uow = _uow(task, [tag])

    with pytest.raises(PermissionDenied):
        await handler.handle(SetTaskTags(task.id, frozenset({tag.id}), NOW), ACTOR, uow)

    assert (tasks.locked, tasks.tags) == ([], frozenset())
