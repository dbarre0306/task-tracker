import uuid

import pytest

from app.modules.tags.domain.errors import TagLimitReached
from app.modules.tags.domain.tag import MAX_TAGS_PER_TEAM, Tag, TagColor
from app.modules.tags.features.create_sample_tags import handler
from app.modules.tags.features.create_sample_tags.handler import CreateSampleTags, SampleTag
from app.modules.tags.features.create_sample_tags.unit_of_work import CreateSampleTagsUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
TEAM_ID = uuid.uuid4()


class FakeTags:
    def __init__(self, count: int = 0) -> None:
        self.count = count
        self.added: list[Tag] = []

    async def count_in_team(self, team_id: uuid.UUID) -> int:
        return self.count

    async def add(self, tag: Tag) -> None:
        self.added.append(tag)


def _samples(count: int) -> list[SampleTag]:
    return [SampleTag(f"tag {n}", TagColor.BLUE, True) for n in range(count)]


async def test_creates_the_tags_in_order_some_inactive(monkeypatch: pytest.MonkeyPatch) -> None:
    spy = stub_authorize(monkeypatch)
    tags = FakeTags()
    samples = [
        SampleTag("bug", TagColor.RED, True),
        SampleTag("holiday launch", TagColor.AMBER, False),
    ]

    created = await handler.handle(
        CreateSampleTags(TEAM_ID, samples), ACTOR, fake_uow(CreateSampleTagsUnitOfWork, tags=tags)
    )

    assert spy.calls == [(ACTOR, Action.TAG_WRITE, TEAM_ID)]
    assert tags.added == created
    assert [(t.team_id, t.name, t.color, t.is_active) for t in created] == [
        (TEAM_ID, "bug", TagColor.RED, True),
        (TEAM_ID, "holiday launch", TagColor.AMBER, False),
    ]


async def test_actor_must_be_allowed_to_write_tags(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch, PermissionDenied())
    uow = fake_uow(CreateSampleTagsUnitOfWork)  # no fakes: any repository access would fail

    with pytest.raises(PermissionDenied):
        await handler.handle(CreateSampleTags(TEAM_ID, _samples(1)), ACTOR, uow)


@pytest.mark.parametrize(("existing", "adding"), [(0, MAX_TAGS_PER_TEAM + 1), (8, 3)])
async def test_the_team_cannot_end_up_with_too_many_tags(
    monkeypatch: pytest.MonkeyPatch, existing: int, adding: int
) -> None:
    stub_authorize(monkeypatch)
    tags = FakeTags(count=existing)
    uow = fake_uow(CreateSampleTagsUnitOfWork, tags=tags)

    with pytest.raises(TagLimitReached):
        await handler.handle(CreateSampleTags(TEAM_ID, _samples(adding)), ACTOR, uow)

    assert tags.added == []


async def test_the_team_may_reach_its_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)
    tags = FakeTags(count=8)
    uow = fake_uow(CreateSampleTagsUnitOfWork, tags=tags)

    await handler.handle(CreateSampleTags(TEAM_ID, _samples(2)), ACTOR, uow)

    assert len(tags.added) == 2
