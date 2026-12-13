import uuid
from datetime import UTC, datetime

import pytest

from app.modules.webhooks.domain.webhook_delivery import DeliveryStatus
from app.queries.webhooks.list_deliveries import handler
from app.queries.webhooks.list_deliveries.handler import ListDeliveries
from app.queries.webhooks.list_deliveries.model import DeliveryItem
from app.queries.webhooks.list_deliveries.unit_of_work import ListDeliveriesUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action, Role
from tests.helpers.authz import authorize_as, stub_authorize
from tests.helpers.uow import fake_uow

T0 = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)
ORG_ID = uuid.uuid4()
WEBHOOK_ID = uuid.uuid4()
ITEM = DeliveryItem(
    id=uuid.uuid4(),
    event="task.created",
    status=DeliveryStatus.SUCCEEDED,
    attempts=1,
    next_attempt_at=T0,
    last_error=None,
    created_at=T0,
    updated_at=T0,
)


class FakeDeliveries:
    def __init__(self, org_id: uuid.UUID | None) -> None:
        self.org_id = org_id
        self.asked: list[tuple[uuid.UUID, int, str | None]] = []

    async def webhook_org(self, webhook_id: uuid.UUID) -> uuid.UUID | None:
        return self.org_id if webhook_id == WEBHOOK_ID else None

    async def list_for_webhook(
        self, webhook_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[DeliveryItem], str]:
        self.asked.append((webhook_id, limit, cursor))
        return [ITEM], "next"


async def test_owner_gets_a_page(monkeypatch: pytest.MonkeyPatch) -> None:
    spy = stub_authorize(monkeypatch)
    actor, deliveries = Actor(uuid.uuid4()), FakeDeliveries(ORG_ID)
    uow = fake_uow(ListDeliveriesUnitOfWork, deliveries=deliveries)

    page = await handler.handle(ListDeliveries(WEBHOOK_ID, "", 20), actor, uow)

    assert spy.calls == [(actor, Action.ORG_MANAGE, ORG_ID)]
    assert (page.deliveries, page.next_cursor) == ([ITEM], "next")
    assert deliveries.asked == [(WEBHOOK_ID, 20, None)]


async def test_an_unknown_webhook_is_not_found_organization() -> None:
    uow = fake_uow(ListDeliveriesUnitOfWork, deliveries=FakeDeliveries(ORG_ID))

    with pytest.raises(NotFound) as caught:
        await handler.handle(ListDeliveries(uuid.uuid4(), "", 20), Actor(uuid.uuid4()), uow)

    assert caught.value.message == NotFound("organization").message


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_read_deliveries(role: Role) -> None:
    deliveries = FakeDeliveries(ORG_ID)
    uow = fake_uow(ListDeliveriesUnitOfWork, deliveries=deliveries, authorize=authorize_as(role))

    with pytest.raises(PermissionDenied):
        await handler.handle(ListDeliveries(WEBHOOK_ID, "", 20), Actor(uuid.uuid4()), uow)

    assert deliveries.asked == []
