import uuid
from datetime import UTC, datetime, timedelta

from app.modules.webhooks.domain.claim import Claimed, DueDelivery
from app.modules.webhooks.features.deliver_webhooks import handler
from app.modules.webhooks.features.deliver_webhooks.unit_of_work import (
    DeliverWebhooksUnitOfWork,
)
from tests.helpers.uow import fake_uow

NOW = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)


class FakeDeliveries:
    def __init__(self, due: list[DueDelivery]) -> None:
        self.due = due
        self.locked_with: list[tuple[datetime, int]] = []
        self.started: list[tuple[list[uuid.UUID], datetime]] = []
        self.failed: list[tuple[list[uuid.UUID], str]] = []

    async def lock_due(self, now: datetime, limit: int) -> list[DueDelivery]:
        self.locked_with.append((now, limit))
        return self.due

    async def start_attempts(self, ids: list[uuid.UUID], lease_until: datetime) -> None:
        self.started.append((ids, lease_until))

    async def fail_unsent(self, ids: list[uuid.UUID], reason: str) -> None:
        self.failed.append((ids, reason))


def _due(*, active: bool = True, deleted: bool = False) -> DueDelivery:
    return DueDelivery(
        id=uuid.uuid4(),
        webhook_id=uuid.uuid4(),
        event="task.created",
        payload={"id": "1"},
        created_at=NOW - timedelta(seconds=5),
        url="https://hooks.example.com/a",
        secret="s3cret",
        webhook_active=active,
        webhook_deleted=deleted,
    )


async def test_live_rows_are_claimed_with_a_lease() -> None:
    first, second = _due(), _due()
    deliveries = FakeDeliveries([first, second])
    uow = fake_uow(DeliverWebhooksUnitOfWork, deliveries=deliveries)

    claimed = await handler.claim(uow, NOW)

    lease_until = NOW + timedelta(minutes=2)
    assert deliveries.locked_with == [(NOW, 10)]
    assert deliveries.started == [([first.id, second.id], lease_until)]
    assert deliveries.failed == []
    assert claimed == [
        Claimed(
            id=d.id,
            webhook_id=d.webhook_id,
            event=d.event,
            payload=d.payload,
            created_at=d.created_at,
            url=d.url,
            secret=d.secret,
            lease_until=lease_until,
        )
        for d in (first, second)
    ]


async def test_batch_size_and_lease_can_be_chosen() -> None:
    deliveries = FakeDeliveries([_due()])
    uow = fake_uow(DeliverWebhooksUnitOfWork, deliveries=deliveries)

    (claimed,) = await handler.claim(uow, NOW, batch_size=3, lease=timedelta(seconds=30))

    assert deliveries.locked_with == [(NOW, 3)]
    assert claimed.lease_until == NOW + timedelta(seconds=30)


async def test_rows_of_disabled_webhooks_are_failed_not_sent() -> None:
    live, disabled = _due(), _due(active=False)
    deliveries = FakeDeliveries([live, disabled])
    uow = fake_uow(DeliverWebhooksUnitOfWork, deliveries=deliveries)

    claimed = await handler.claim(uow, NOW)

    assert [c.id for c in claimed] == [live.id]
    assert deliveries.failed == [([disabled.id], "webhook disabled")]


async def test_rows_of_deleted_webhooks_are_failed_not_sent() -> None:
    gone = _due(deleted=True)
    gone_and_disabled = _due(active=False, deleted=True)
    deliveries = FakeDeliveries([gone, gone_and_disabled])
    uow = fake_uow(DeliverWebhooksUnitOfWork, deliveries=deliveries)

    claimed = await handler.claim(uow, NOW)

    assert claimed == []
    assert deliveries.started == []
    assert deliveries.failed == [([gone.id, gone_and_disabled.id], "webhook deleted")]


async def test_nothing_due_writes_nothing() -> None:
    deliveries = FakeDeliveries([])
    uow = fake_uow(DeliverWebhooksUnitOfWork, deliveries=deliveries)

    assert await handler.claim(uow, NOW) == []
    assert (deliveries.started, deliveries.failed) == ([], [])
