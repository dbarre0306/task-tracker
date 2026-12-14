import uuid

import pytest

from app.modules.tags.domain.tag import TagColor
from app.queries.tags.list_tags import handler
from app.queries.tags.list_tags.handler import ListTags
from app.queries.tags.list_tags.model import ActiveFilter, SortDirection, TagListItem, TagSort
from app.queries.tags.list_tags.unit_of_work import ListTagsUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())


class FakeTagList:
    def __init__(self, page: list[TagListItem], has_more: bool) -> None:
        self.page = page
        self.has_more = has_more
        self.calls: list[tuple[uuid.UUID, str, ActiveFilter, TagSort, SortDirection, int]] = []

    async def list_for_team(
        self,
        team_id: uuid.UUID,
        *,
        text: str,
        active: ActiveFilter,
        sort: TagSort,
        direction: SortDirection,
        limit: int,
    ) -> tuple[list[TagListItem], bool]:
        self.calls.append((team_id, text, active, sort, direction, limit))
        return self.page, self.has_more


async def test_passes_search_state_sort_and_limit_and_returns_the_page(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    spy = stub_authorize(monkeypatch)
    team_id = uuid.uuid4()
    page = [TagListItem(uuid.uuid4(), team_id, "Bug", TagColor.RED, True)]
    tags = FakeTagList(page, True)
    uow = fake_uow(ListTagsUnitOfWork, tag_list=tags)
    cmd = ListTags(team_id, "bug", ActiveFilter.ACTIVE, TagSort.ACTIVE, SortDirection.DESC, 7)

    result = await handler.handle(cmd, ACTOR, uow)

    assert spy.calls == [(ACTOR, Action.TEAM_READ, team_id)]
    assert tags.calls == [
        (team_id, "bug", ActiveFilter.ACTIVE, TagSort.ACTIVE, SortDirection.DESC, 7)
    ]
    assert (result.tags, result.has_more) == (page, True)


async def test_a_non_member_is_refused_before_the_query(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch, NotFound("team"))
    uow = fake_uow(ListTagsUnitOfWork)  # no fakes: any query access would fail
    cmd = ListTags(uuid.uuid4(), "", ActiveFilter.ALL, TagSort.NAME, SortDirection.ASC, 25)

    with pytest.raises(NotFound):
        await handler.handle(cmd, ACTOR, uow)
