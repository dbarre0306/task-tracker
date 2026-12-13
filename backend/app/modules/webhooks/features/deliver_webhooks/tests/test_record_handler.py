import uuid
from datetime import UTC, datetime, timedelta

from app.modules.webhooks.domain.claim import SendResult
from app.modules.webhooks.domain.webhook import AUTO_DISABLED_REASON
from app.modules.webhooks.domain.webhook_delivery import (
    CANCELLED_DISABLED,
    DeliveryStatus,
    WebhookDelivery,
)
from app.modules.webhooks.features.deliver_webhooks import handler
from app.modules.webhooks.features.deliver_webhooks.unit_of_work import (
    DeliverWebhooksUnitOfWork,
)
from tests.helpers.uow import fake_uow

NOW = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)
LEASE_UNTIL = NOW + timedelta(minutes=1)
DELAYS = [timedelta(seconds=30), timedelta(minutes=2)]
WEBHOOK_ID = uuid.uuid4()


class FakeDeliveries:
    def __init__(self, delivery: WebhookDelivery | None) -> None:
        self.delivery = delivery
        self.cancelled: list[tuple[uuid.UUID, str]] = []

    async def lock(self, delivery_id: uuid.UUID) -> WebhookDelivery | None:
        if self.delivery is not None and self.delivery.id == delivery_id:
            return self.delivery
        return None

    async def cancel_pending(self, webhook_id: uuid.UUID, reason: str) -> int:
        self.cancelled.append((webhook_id, reason))
        return 2


class FakeWebhooks:
    def __init__(self, failures: int = 0, active: bool = True) -> None:
        self.failures = failures
        self.active = active
        self.disabled: list[tuple[uuid.UUID, datetime, str]] = []

    async def reset_failures(self, webhook_id: uuid.UUID) -> None:
        self.failures = 0

    async def count_failure(self, webhook_id: uuid.UUID) -> int:
        self.failures += 1
        return self.failures

    async def disable(self, webhook_id: uuid.UUID, now: datetime, reason: str) -> bool:
        if not self.active:
            return False
        self.active = False
        self.disabled.append((webhook_id, now, reason))
        return True


def _in_flight(attempts: int = 0, lease_until: datetime = LEASE_UNTIL) -> WebhookDelivery:
    return WebhookDelivery(
        WEBHOOK_ID,
        "task.created",
        {"id": "t1"},
        DeliveryStatus.IN_FLIGHT,
        attempts=attempts,
        next_attempt_at=lease_until,
    )


def _result(delivery: WebhookDelivery, *, ok: bool) -> SendResult:
    return SendResult(delivery.id, LEASE_UNTIL, ok=ok, error=None if ok else "HTTP 500")


def _uow(deliveries: FakeDeliveries, webhooks: FakeWebhooks) -> DeliverWebhooksUnitOfWork:
    return fake_uow(DeliverWebhooksUnitOfWork, deliveries=deliveries, webhooks=webhooks)


async def test_success_marks_succeeded_and_resets_the_count() -> None:
    delivery = _in_flight()
    webhooks = FakeWebhooks(failures=2)

    await handler.record(
        _result(delivery, ok=True), _uow(FakeDeliveries(delivery), webhooks), NOW, DELAYS
    )

    assert delivery.status == DeliveryStatus.SUCCEEDED
    assert delivery.attempts == 1
    assert webhooks.failures == 0


async def test_a_retryable_failure_leaves_the_count_alone() -> None:
    delivery = _in_flight(attempts=0)
    webhooks = FakeWebhooks(failures=2)

    await handler.record(
        _result(delivery, ok=False), _uow(FakeDeliveries(delivery), webhooks), NOW, DELAYS
    )

    assert delivery.status == DeliveryStatus.PENDING
    assert delivery.next_attempt_at == NOW + timedelta(seconds=30)
    assert delivery.last_error == "HTTP 500"
    assert webhooks.failures == 2


async def test_an_exhausted_delivery_counts_one_failure() -> None:
    delivery = _in_flight(attempts=2)
    webhooks = FakeWebhooks(failures=0)

    await handler.record(
        _result(delivery, ok=False), _uow(FakeDeliveries(delivery), webhooks), NOW, DELAYS
    )

    assert delivery.status == DeliveryStatus.FAILED
    assert delivery.attempts == 3
    assert webhooks.failures == 1
    assert webhooks.active


async def test_the_third_exhausted_delivery_disables_and_cancels_pending() -> None:
    delivery = _in_flight(attempts=2)
    deliveries = FakeDeliveries(delivery)
    webhooks = FakeWebhooks(failures=2)

    await handler.record(_result(delivery, ok=False), _uow(deliveries, webhooks), NOW, DELAYS)

    assert webhooks.failures == 3
    assert webhooks.disabled == [(WEBHOOK_ID, NOW, AUTO_DISABLED_REASON)]
    assert deliveries.cancelled == [(WEBHOOK_ID, CANCELLED_DISABLED)]


async def test_an_already_disabled_webhook_is_not_disabled_again() -> None:
    delivery = _in_flight(attempts=2)
    deliveries = FakeDeliveries(delivery)
    webhooks = FakeWebhooks(failures=3, active=False)

    await handler.record(_result(delivery, ok=False), _uow(deliveries, webhooks), NOW, DELAYS)

    assert webhooks.failures == 4
    assert webhooks.disabled == []
    assert deliveries.cancelled == []


async def test_a_result_for_a_reclaimed_row_is_ignored() -> None:
    later_lease = LEASE_UNTIL + timedelta(minutes=2)
    delivery = _in_flight(attempts=1, lease_until=later_lease)  # another worker took it over
    webhooks = FakeWebhooks(failures=1)

    await handler.record(
        _result(delivery, ok=False), _uow(FakeDeliveries(delivery), webhooks), NOW, DELAYS
    )

    assert delivery.status == DeliveryStatus.IN_FLIGHT
    assert delivery.attempts == 1
    assert delivery.next_attempt_at == later_lease
    assert webhooks.failures == 1


async def test_a_result_for_a_finished_row_is_ignored() -> None:
    delivery = _in_flight()
    delivery.status = DeliveryStatus.FAILED  # cancelled while being sent
    webhooks = FakeWebhooks(failures=1)

    await handler.record(
        _result(delivery, ok=True), _uow(FakeDeliveries(delivery), webhooks), NOW, DELAYS
    )

    assert delivery.status == DeliveryStatus.FAILED
    assert delivery.attempts == 0
    assert webhooks.failures == 1


async def test_a_result_for_a_missing_row_is_ignored() -> None:
    delivery = _in_flight()
    webhooks = FakeWebhooks(failures=1)

    await handler.record(
        _result(delivery, ok=True), _uow(FakeDeliveries(None), webhooks), NOW, DELAYS
    )

    assert webhooks.failures == 1


async def test_a_late_success_does_not_re_enable() -> None:
    delivery = _in_flight()
    webhooks = FakeWebhooks(failures=3, active=False)

    await handler.record(
        _result(delivery, ok=True), _uow(FakeDeliveries(delivery), webhooks), NOW, DELAYS
    )

    assert delivery.status == DeliveryStatus.SUCCEEDED
    assert not webhooks.active
    assert webhooks.disabled == []
