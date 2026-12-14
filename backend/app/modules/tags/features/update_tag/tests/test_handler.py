import uuid
from typing import Any

import pytest

from app.modules.tags.domain.tag import Tag, TagColor, TagEdits
from app.modules.tags.features.update_tag import handler
from app.modules.tags.features.update_tag.handler import UpdateTag
from app.modules.tags.features.update_tag.unit_of_work import UpdateTagUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())


class FakeTags:
    def __init__(self, *tags: Tag) -> None:
        self.by_id = {t.id: t for t in tags}
        self.saved: list[Tag] = []

    async def get(self, tag_id: uuid.UUID) -> Tag | None:
        return self.by_id.get(tag_id)

    async def save(self, tag: Tag) -> None:
        self.saved.append(tag)


class FakeAudit:
    def __init__(self) -> None:
        self.entries: list[dict[str, Any]] = []

    async def __call__(self, **entry: Any) -> None:
        self.entries.append(entry)


def _setup(tag: Tag) -> tuple[FakeTags, FakeAudit, UpdateTagUnitOfWork]:
    tags, audit = FakeTags(tag), FakeAudit()
    return tags, audit, fake_uow(UpdateTagUnitOfWork, tags=tags, record_entry=audit)


async def test_changes_the_tag_saves_it_and_audits_what_changed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    spy = stub_authorize(monkeypatch)
    tag = Tag(uuid.uuid4(), "Bug", TagColor.RED)
    tags, audit, uow = _setup(tag)
    edits = TagEdits(name="Defect", color=TagColor.BLUE, is_active=False)

    result = await handler.handle(UpdateTag(tag.id, edits), ACTOR, uow)

    assert spy.calls == [(ACTOR, Action.TAG_WRITE, tag.team_id)]
    assert result is tag
    assert (tag.name, tag.color, tag.is_active) == ("Defect", TagColor.BLUE, False)
    assert tags.saved == [tag]
    assert audit.entries == [
        {
            "team_id": tag.team_id,
            "actor_id": ACTOR.user_id,
            "action": "tag.updated",
            "entity_type": "tag",
            "entity_id": tag.id,
            "changes": {
                "before": {"name": "Bug", "color": "red", "is_active": True},
                "after": {"name": "Defect", "color": "blue", "is_active": False},
            },
        }
    ]


async def test_an_edit_that_changes_nothing_is_neither_saved_nor_audited(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stub_authorize(monkeypatch)
    tag = Tag(uuid.uuid4(), "Bug", TagColor.RED)
    tags, audit, uow = _setup(tag)

    await handler.handle(UpdateTag(tag.id, TagEdits(name="Bug", is_active=True)), ACTOR, uow)

    assert (tags.saved, audit.entries) == ([], [])


async def test_a_missing_tag_is_not_found_before_authorizing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    spy = stub_authorize(monkeypatch)
    uow = fake_uow(UpdateTagUnitOfWork, tags=FakeTags())

    with pytest.raises(NotFound):
        await handler.handle(UpdateTag(uuid.uuid4(), TagEdits(name="X")), ACTOR, uow)

    assert spy.calls == []


async def test_a_refused_actor_changes_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch, PermissionDenied())
    tag = Tag(uuid.uuid4(), "Bug", TagColor.RED)
    tags, audit, uow = _setup(tag)

    with pytest.raises(PermissionDenied):
        await handler.handle(UpdateTag(tag.id, TagEdits(name="Defect")), ACTOR, uow)

    assert tag.name == "Bug"
    assert (tags.saved, audit.entries) == ([], [])
