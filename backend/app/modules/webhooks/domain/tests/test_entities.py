import uuid

from app.modules.webhooks.domain.webhook import Webhook
from app.modules.webhooks.domain.webhook_delivery import DeliveryStatus, WebhookDelivery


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
