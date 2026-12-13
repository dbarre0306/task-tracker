"""The worker's steps, free of HTTP and SQL: claim deliveries to send, then record each
result. `worker.py` runs them in their own transactions with the sends in between."""

from collections.abc import Sequence
from datetime import datetime, timedelta

from app.modules.webhooks.domain.claim import Claimed, DueDelivery, SendResult
from app.modules.webhooks.domain.webhook import AUTO_DISABLED_REASON, should_auto_disable
from app.modules.webhooks.domain.webhook_delivery import (
    CANCELLED_DELETED,
    CANCELLED_DISABLED,
    DeliveryStatus,
    WebhookDelivery,
)
from app.modules.webhooks.features.deliver_webhooks.unit_of_work import (
    DeliverWebhooksUnitOfWork,
)

BATCH_SIZE = 10
LEASE = timedelta(minutes=2)
"""How long a worker owns a claimed delivery: well past a batch's sends (10s timeout each,
sent together), so only a worker that died loses its claim."""


def is_sendable(due: DueDelivery) -> bool:
    """Whether the delivery's webhook still wants it: not deleted and not disabled."""
    return due.webhook_active and not due.webhook_deleted


def why_unsendable(due: DueDelivery) -> str:
    """The error a delivery gets when its webhook no longer takes deliveries."""
    return CANCELLED_DELETED if due.webhook_deleted else CANCELLED_DISABLED


async def claim(
    uow: DeliverWebhooksUnitOfWork,
    now: datetime,
    *,
    batch_size: int = BATCH_SIZE,
    lease: timedelta = LEASE,
) -> list[Claimed]:
    """Take up to `batch_size` due deliveries for this worker until `now + lease`.

    A due delivery whose webhook was deleted or disabled after it was queued is failed here
    instead of sent. The caller commits before sending, so no lock is held during HTTP.
    """
    due = await uow.deliveries.lock_due(now, batch_size)
    sendable = [d for d in due if is_sendable(d)]
    unsendable = [d for d in due if not is_sendable(d)]
    for reason in (CANCELLED_DELETED, CANCELLED_DISABLED):
        ids = [d.id for d in unsendable if why_unsendable(d) == reason]
        if ids:
            await uow.deliveries.fail_unsent(ids, reason)
    if not sendable:
        return []
    lease_until = now + lease
    await uow.deliveries.start_attempts([d.id for d in sendable], lease_until)
    return [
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
        for d in sendable
    ]


def is_still_our_claim(delivery: WebhookDelivery, result: SendResult) -> bool:
    """Whether the row is still in flight under the lease this attempt was sent with. If not,
    another worker reclaimed it after the lease ran out, or it was cancelled meanwhile, and
    this late result must not overwrite what happened since."""
    return (
        delivery.status == DeliveryStatus.IN_FLIGHT
        and delivery.next_attempt_at == result.lease_until
    )


async def record(
    result: SendResult,
    uow: DeliverWebhooksUnitOfWork,
    now: datetime,
    delays: Sequence[timedelta],
) -> None:
    """Save one attempt's outcome; the caller commits, one result per transaction.

    A success ends the webhook's run of failures. A failure schedules the next retry from
    `delays`; once none is left the delivery is `failed` and counts toward the webhook's run.
    The delivery that makes the run reach the limit disables the webhook (only an owner turns
    it back on) and cancels its other pending deliveries.
    """
    delivery = await uow.deliveries.lock(result.delivery_id)
    if delivery is None or not is_still_our_claim(delivery, result):
        return
    if result.ok:
        delivery.record_success()
        await uow.webhooks.reset_failures(delivery.webhook_id)
        return
    exhausted = delivery.record_failure(now, result.error or "unknown error", delays)
    if not exhausted:
        return
    failures = await uow.webhooks.count_failure(delivery.webhook_id)
    if not should_auto_disable(failures):
        return
    disabled = await uow.webhooks.disable(delivery.webhook_id, now, AUTO_DISABLED_REASON)
    if disabled:
        await uow.deliveries.cancel_pending(delivery.webhook_id, CANCELLED_DISABLED)
