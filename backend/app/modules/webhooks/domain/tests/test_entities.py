import uuid
from datetime import UTC, datetime, timedelta

from app.modules.webhooks.domain.webhook import (
    AUTO_DISABLE_AFTER,
    AUTO_DISABLED_REASON,
    Webhook,
    should_auto_disable,
)
from app.modules.webhooks.domain.webhook_delivery import (
    CANCELLED_DELETED,
    CANCELLED_DISABLED,
    MAX_ERROR_LENGTH,
    DeliveryStatus,
    WebhookDelivery,
)


def test_webhook_is_active_by_default() -> None:
    hook = Webhook(uuid.uuid4(), "https://example.test/hook", "s3cret", ["task.created"])

    assert hook.is_active is True
    assert hook.events == ["task.created"]


def test_delivery_starts_pending_with_no_attempts() -> None:
    delivery = WebhookDelivery(uuid.uuid4(), "task.created", {"id": 1})

    assert delivery.status is DeliveryStatus.PENDING
    assert delivery.attempts == 0
    assert delivery.next_attempt_at is None
    assert delivery.last_error is None


def test_delivery_status_values_are_the_stored_names() -> None:
    assert [s.value for s in DeliveryStatus] == ["pending", "in_flight", "succeeded", "failed"]


T0 = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)
DELAYS = [timedelta(seconds=30), timedelta(minutes=2)]


def _delivery() -> WebhookDelivery:
    return WebhookDelivery(uuid.uuid4(), "task.created", {"id": 1})


def test_failure_schedules_the_next_retry_from_the_delays() -> None:
    delivery = _delivery()

    exhausted = delivery.record_failure(T0, "HTTP 500", DELAYS)

    assert exhausted is False
    assert delivery.status is DeliveryStatus.PENDING
    assert delivery.attempts == 1
    assert delivery.next_attempt_at == T0 + timedelta(seconds=30)
    assert delivery.last_error == "HTTP 500"


def test_each_retry_waits_for_its_own_delay() -> None:
    delivery = _delivery()
    delivery.record_failure(T0, "HTTP 500", DELAYS)

    delivery.record_failure(T0, "HTTP 502", DELAYS)
    assert delivery.next_attempt_at == T0 + timedelta(minutes=2)


def test_the_failure_after_the_last_delay_exhausts_the_delivery() -> None:
    delivery = _delivery()

    results = [delivery.record_failure(T0, "HTTP 500", DELAYS) for _ in range(3)]

    assert results == [False, False, True]
    assert delivery.status is DeliveryStatus.FAILED
    assert delivery.attempts == 3


def test_success_counts_the_attempt_and_clears_the_error() -> None:
    delivery = _delivery()
    delivery.record_failure(T0, "HTTP 500", DELAYS)

    delivery.record_success()

    assert delivery.status is DeliveryStatus.SUCCEEDED
    assert delivery.attempts == 2
    assert delivery.last_error is None


def test_long_errors_are_truncated() -> None:
    delivery = _delivery()

    delivery.record_failure(T0, "x" * 600, DELAYS)

    assert delivery.last_error == "x" * MAX_ERROR_LENGTH
    assert MAX_ERROR_LENGTH == 500


def test_should_auto_disable_at_three() -> None:
    assert AUTO_DISABLE_AFTER == 3
    assert should_auto_disable(2) is False
    assert should_auto_disable(3) is True


def test_webhook_starts_with_no_failures_and_not_disabled_or_deleted() -> None:
    hook = Webhook(uuid.uuid4(), "https://example.test/hook", "s3cret", ["task.created"])

    assert hook.consecutive_failures == 0
    assert (hook.disabled_at, hook.disabled_reason, hook.deleted_at) == (None, None, None)


def test_enable_clears_the_disabled_state_and_the_count() -> None:
    hook = Webhook(
        uuid.uuid4(),
        "https://example.test/hook",
        "s3cret",
        ["task.created"],
        is_active=False,
        disabled_at=T0,
        disabled_reason=AUTO_DISABLED_REASON,
        consecutive_failures=3,
    )

    hook.enable()

    assert hook.is_active is True
    assert (hook.disabled_at, hook.disabled_reason, hook.consecutive_failures) == (None, None, 0)


def test_soft_delete_stamps_deleted_at() -> None:
    hook = Webhook(uuid.uuid4(), "https://example.test/hook", "s3cret", ["task.created"])

    hook.soft_delete(T0)

    assert hook.deleted_at == T0


def test_cancellation_reasons() -> None:
    assert (CANCELLED_DELETED, CANCELLED_DISABLED) == ("webhook deleted", "webhook disabled")
    assert AUTO_DISABLED_REASON == "3 deliveries in a row failed"
