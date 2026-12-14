import uuid

from app.modules.webhooks.domain.webhook import Webhook
from app.modules.webhooks.domain.webhook_delivery import DeliveryStatus, WebhookDelivery
from app.modules.webhooks.features.enqueue.handler import Enqueue, handle
from app.modules.webhooks.features.enqueue.unit_of_work import EnqueueUnitOfWork
from tests.helpers.uow import fake_uow


class FakeWebhooks:
    def __init__(self, *hooks: Webhook) -> None:
        self._hooks = list(hooks)

    async def active_for_event(self, team_id: uuid.UUID, event: str) -> list[Webhook]:
        return self._hooks


class FakeDeliveries:
    def __init__(self) -> None:
        self.added: list[WebhookDelivery] = []

    async def add(self, delivery: WebhookDelivery) -> None:
        self.added.append(delivery)


async def test_adds_a_pending_delivery_per_webhook() -> None:
    team_id = uuid.uuid4()
    first = Webhook(team_id, "https://a.test", "s", ["task.created"])
    second = Webhook(team_id, "https://b.test", "s", ["task.created"])
    deliveries = FakeDeliveries()
    uow = fake_uow(EnqueueUnitOfWork, webhooks=FakeWebhooks(first, second), deliveries=deliveries)

    await handle(Enqueue(team_id, "task.created", {"id": "t1"}), uow)

    assert [d.webhook_id for d in deliveries.added] == [first.id, second.id]
    for delivery in deliveries.added:
        assert (delivery.event, delivery.payload) == ("task.created", {"id": "t1"})
        assert (delivery.status, delivery.attempts) == (DeliveryStatus.PENDING, 0)


async def test_no_matching_webhooks_adds_nothing() -> None:
    deliveries = FakeDeliveries()
    uow = fake_uow(EnqueueUnitOfWork, webhooks=FakeWebhooks(), deliveries=deliveries)

    await handle(Enqueue(uuid.uuid4(), "task.created", {}), uow)

    assert deliveries.added == []
