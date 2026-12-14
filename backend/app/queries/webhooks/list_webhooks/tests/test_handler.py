import uuid
from datetime import UTC, datetime

import pytest

from app.queries.webhooks.list_webhooks import handler
from app.queries.webhooks.list_webhooks.handler import ListWebhooks
from app.queries.webhooks.list_webhooks.model import WebhookListItem
from app.queries.webhooks.list_webhooks.unit_of_work import ListWebhooksUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import PermissionDenied
from app.shared.domain.permissions import Action, Role
from tests.helpers.authz import authorize_as, stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())


class FakeWebhookList:
    def __init__(self, page: list[WebhookListItem], has_more: bool) -> None:
        self.page = page
        self.has_more = has_more
        self.calls: list[tuple[uuid.UUID, int]] = []

    async def list_for_team(
        self, team_id: uuid.UUID, *, limit: int
    ) -> tuple[list[WebhookListItem], bool]:
        self.calls.append((team_id, limit))
        return self.page, self.has_more


def _item() -> WebhookListItem:
    return WebhookListItem(
        id=uuid.uuid4(),
        url="https://hooks.example.com/a",
        events=["task.created"],
        is_active=True,
        disabled_at=None,
        disabled_reason=None,
        consecutive_failures=0,
        created_at=datetime(2026, 12, 12, tzinfo=UTC),
    )


async def test_owner_gets_the_page(monkeypatch: pytest.MonkeyPatch) -> None:
    spy = stub_authorize(monkeypatch)
    team_id, page = uuid.uuid4(), [_item()]
    hooks = FakeWebhookList(page, True)
    uow = fake_uow(ListWebhooksUnitOfWork, webhook_list=hooks)

    result = await handler.handle(ListWebhooks(team_id, 7), ACTOR, uow)

    assert spy.calls == [(ACTOR, Action.TEAM_MANAGE, team_id)]
    assert hooks.calls == [(team_id, 7)]
    assert (result.webhooks, result.has_more) == (page, True)


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_list(role: Role) -> None:
    uow = fake_uow(ListWebhooksUnitOfWork, authorize=authorize_as(role))  # no query fake

    with pytest.raises(PermissionDenied):
        await handler.handle(ListWebhooks(uuid.uuid4(), 50), ACTOR, uow)
