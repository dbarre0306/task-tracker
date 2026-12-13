"""The worker's steps, free of HTTP and SQL: claim deliveries to send (here), then record each
result. `worker.py` runs them in their own transactions with the sends in between."""

from datetime import datetime, timedelta

from app.modules.webhooks.domain.claim import Claimed, DueDelivery
from app.modules.webhooks.domain.webhook_delivery import CANCELLED_DELETED, CANCELLED_DISABLED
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
