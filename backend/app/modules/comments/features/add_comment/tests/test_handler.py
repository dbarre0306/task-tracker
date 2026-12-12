import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from app.modules.comments.domain.comment import Comment
from app.modules.comments.features.add_comment import handler
from app.modules.comments.features.add_comment.handler import AddComment
from app.modules.comments.features.add_comment.unit_of_work import AddCommentUnitOfWork
from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.features.find_task.local_endpoint import TaskDTO
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
WHEN = datetime(2026, 12, 11, 9, 30, tzinfo=UTC)
PROJECT = ProjectDTO(id=uuid.uuid4(), org_id=uuid.uuid4(), key="API", name="Public API")
TASK = TaskDTO(id=uuid.uuid4(), project_id=PROJECT.id, key="API-7")


class FakeComments:
    def __init__(self) -> None:
        self.added: list[Comment] = []

    async def add(self, comment: Comment) -> None:
        self.added.append(comment)


class Finder[T]:
    def __init__(self, *found: T) -> None:
        self._by_id = {f.id: f for f in found}  # type: ignore[attr-defined]

    async def __call__(self, id_: uuid.UUID) -> T | None:
        return self._by_id.get(id_)


class Recorder:
    def __init__(self) -> None:
        self.calls: list[Any] = []

    async def __call__(self, *args: Any, **kwargs: Any) -> None:
        self.calls.append(kwargs or args)


def _setup(
    tasks: tuple[TaskDTO, ...] = (TASK,), projects: tuple[ProjectDTO, ...] = (PROJECT,)
) -> tuple[FakeComments, Recorder, Recorder, AddCommentUnitOfWork]:
    comments, audit, events = FakeComments(), Recorder(), Recorder()
    uow = fake_uow(
        AddCommentUnitOfWork,
        comments=comments,
        find_task=Finder(*tasks),
        find_project=Finder(*projects),
        record_entry=audit,
        enqueue_event=events,
    )
    return comments, audit, events, uow


async def test_adds_the_comment_audits_it_and_sends_a_webhook(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    spy = stub_authorize(monkeypatch)
    comments, audit, events, uow = _setup()

    comment = await handler.handle(AddComment(TASK.id, "Looks good", WHEN), ACTOR, uow)

    assert spy.calls == [(ACTOR, Action.COMMENT_WRITE, PROJECT.org_id)]
    assert comments.added == [comment]
    assert (comment.task_id, comment.author_id, comment.body, comment.created_at) == (
        TASK.id,
        ACTOR.user_id,
        "Looks good",
        WHEN,
    )
    assert audit.calls == [
        {
            "org_id": PROJECT.org_id,
            "actor_id": ACTOR.user_id,
            "action": "comment.created",
            "entity_type": "comment",
            "entity_id": comment.id,
            "changes": {"after": {"task": "API-7", "body": "Looks good"}},
        }
    ]
    assert events.calls == [
        (
            PROJECT.org_id,
            "comment.created",
            {
                "id": str(comment.id),
                "task_id": str(TASK.id),
                "task_key": "API-7",
                "author_id": str(ACTOR.user_id),
                "body": "Looks good",
                "created_at": "2026-12-11T09:30:00+00:00",
            },
        )
    ]


async def test_missing_task_is_not_found_before_any_check(monkeypatch: pytest.MonkeyPatch) -> None:
    spy = stub_authorize(monkeypatch)
    comments, audit, events, uow = _setup(tasks=())

    with pytest.raises(NotFound):
        await handler.handle(AddComment(uuid.uuid4(), "Hi", WHEN), ACTOR, uow)

    assert spy.calls == []
    assert (comments.added, audit.calls, events.calls) == ([], [], [])


async def test_task_in_a_deleted_project_is_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    spy = stub_authorize(monkeypatch)
    comments, audit, events, uow = _setup(projects=())

    with pytest.raises(NotFound):
        await handler.handle(AddComment(TASK.id, "Hi", WHEN), ACTOR, uow)

    assert spy.calls == []
    assert (comments.added, audit.calls, events.calls) == ([], [], [])


async def test_a_refused_actor_adds_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch, NotFound("organization"))
    comments, audit, events, uow = _setup()

    with pytest.raises(NotFound):
        await handler.handle(AddComment(TASK.id, "Hi", WHEN), ACTOR, uow)

    assert (comments.added, audit.calls, events.calls) == ([], [], [])


async def test_a_denied_actor_adds_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch, PermissionDenied())
    comments, audit, events, uow = _setup()

    with pytest.raises(PermissionDenied):
        await handler.handle(AddComment(TASK.id, "Hi", WHEN), ACTOR, uow)

    assert (comments.added, audit.calls, events.calls) == ([], [], [])
