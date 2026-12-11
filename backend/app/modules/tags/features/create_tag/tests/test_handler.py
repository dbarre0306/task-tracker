import uuid
from typing import Any

import pytest

from app.modules.tags.domain.tag import Tag, TagColor
from app.modules.tags.features.create_tag import handler
from app.modules.tags.features.create_tag.handler import CreateTag
from app.modules.tags.features.create_tag.unit_of_work import CreateTagUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow


class FakeTags:
    def __init__(self) -> None:
        self.added: list[Tag] = []

    async def add(self, tag: Tag) -> None:
        self.added.append(tag)


class FakeAudit:
    def __init__(self) -> None:
        self.entries: list[dict[str, Any]] = []

    async def __call__(self, **entry: Any) -> None:
        self.entries.append(entry)


async def test_creates_the_tag_in_the_org(monkeypatch: pytest.MonkeyPatch) -> None:
    spy = stub_authorize(monkeypatch)
    org_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    tags, audit = FakeTags(), FakeAudit()
    uow = fake_uow(CreateTagUnitOfWork, tags=tags, record_entry=audit)

    tag = await handler.handle(CreateTag(org_id, "Bug", TagColor.RED), actor, uow)

    assert spy.calls == [(actor, Action.TAG_WRITE, org_id)]
    assert tags.added == [tag]
    assert (tag.org_id, tag.name, tag.color, tag.is_active) == (org_id, "Bug", TagColor.RED, True)
    assert audit.entries == [
        {
            "org_id": org_id,
            "actor_id": actor.user_id,
            "action": "tag.created",
            "entity_type": "tag",
            "entity_id": tag.id,
            "changes": {"after": {"name": "Bug", "color": "red", "is_active": True}},
        }
    ]


async def test_denied_actor_is_rejected_before_anything_else(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    org_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    stub_authorize(monkeypatch, PermissionDenied())
    uow = fake_uow(CreateTagUnitOfWork)  # no fakes: any repository access would fail

    with pytest.raises(PermissionDenied):
        await handler.handle(CreateTag(org_id, "Bug", TagColor.RED), actor, uow)
