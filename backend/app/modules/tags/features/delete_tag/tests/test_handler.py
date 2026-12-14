import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from app.modules.tags.domain.tag import Tag, TagColor
from app.modules.tags.features.delete_tag import handler
from app.modules.tags.features.delete_tag.handler import DeleteTag
from app.modules.tags.features.delete_tag.unit_of_work import DeleteTagUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
WHEN = datetime(2026, 12, 11, 9, 30, tzinfo=UTC)


class FakeTags:
    def __init__(self, *tags: Tag) -> None:
        self.by_id = {t.id: t for t in tags}
        self.removed: list[Tag] = []

    async def get(self, tag_id: uuid.UUID) -> Tag | None:
        return self.by_id.get(tag_id)

    async def remove(self, tag: Tag) -> None:
        self.removed.append(tag)


class Recorder:
    def __init__(self) -> None:
        self.calls: list[Any] = []

    async def __call__(self, *args: Any, **kwargs: Any) -> None:
        self.calls.append(kwargs or args)


def _setup(*tags: Tag) -> tuple[FakeTags, Recorder, Recorder, DeleteTagUnitOfWork]:
    repo, audit, events = FakeTags(*tags), Recorder(), Recorder()
    uow = fake_uow(DeleteTagUnitOfWork, tags=repo, record_entry=audit, enqueue_event=events)
    return repo, audit, events, uow


async def test_deletes_the_tag_audits_it_and_sends_a_webhook(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    spy = stub_authorize(monkeypatch)
    tag = Tag(uuid.uuid4(), "Bug", TagColor.RED)
    tags, audit, events, uow = _setup(tag)

    await handler.handle(DeleteTag(tag.id, WHEN), ACTOR, uow)

    assert spy.calls == [(ACTOR, Action.TAG_WRITE, tag.team_id)]
    assert tags.removed == [tag]
    assert audit.calls == [
        {
            "team_id": tag.team_id,
            "actor_id": ACTOR.user_id,
            "action": "tag.deleted",
            "entity_type": "tag",
            "entity_id": tag.id,
            "changes": {"before": {"name": "Bug", "color": "red", "is_active": True}},
        }
    ]
    assert events.calls == [
        (
            tag.team_id,
            "tag.deleted",
            {"id": str(tag.id), "name": "Bug", "deleted_at": "2026-12-11T09:30:00+00:00"},
        )
    ]


async def test_missing_tag_is_not_found_before_any_check(monkeypatch: pytest.MonkeyPatch) -> None:
    spy = stub_authorize(monkeypatch)
    tags, audit, events, uow = _setup()

    with pytest.raises(NotFound):
        await handler.handle(DeleteTag(uuid.uuid4(), WHEN), ACTOR, uow)

    assert spy.calls == []
    assert (tags.removed, audit.calls, events.calls) == ([], [], [])


async def test_a_refused_actor_deletes_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch, PermissionDenied())
    tag = Tag(uuid.uuid4(), "Bug", TagColor.RED)
    tags, audit, events, uow = _setup(tag)

    with pytest.raises(PermissionDenied):
        await handler.handle(DeleteTag(tag.id, WHEN), ACTOR, uow)

    assert (tags.removed, audit.calls, events.calls) == ([], [], [])
