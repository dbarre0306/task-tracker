"""The delivery worker's loop: claim due deliveries, send them, record each result.

The one place outside `get_session` that commits: the worker has no request, so it opens its
own sessions. Each step is its own transaction, so no row lock is held while a webhook is
being called: the claim commits the lease first, the sends run with no transaction open, and
each result commits on its own (one that fails to save doesn't lose the others; its lease runs
out and the delivery is sent again, hence at-least-once with `X-Delivery-Id`).
"""

import asyncio
import logging
from collections.abc import Callable, Sequence
from datetime import datetime, timedelta

from app.modules.webhooks.domain.claim import SendResult
from app.modules.webhooks.features.deliver_webhooks import handler
from app.modules.webhooks.features.deliver_webhooks.sender import Sender
from app.modules.webhooks.features.deliver_webhooks.unit_of_work import (
    DeliverWebhooksUnitOfWork,
)
from app.persistence.session import commit_session, get_sessionmaker
from app.shared.clock import now

logger = logging.getLogger(__name__)


async def run_once(
    sender: Sender,
    delays: Sequence[timedelta],
    *,
    batch_size: int = handler.BATCH_SIZE,
    clock: Callable[[], datetime] = now,
) -> int:
    """One pass: claim up to `batch_size` due deliveries, send them together, record each.
    Returns how many were claimed, so the loop knows whether more may be waiting."""
    maker = get_sessionmaker()
    async with maker() as session:
        claimed = await handler.claim(
            DeliverWebhooksUnitOfWork(session), clock(), batch_size=batch_size
        )
        await commit_session(session)
    if not claimed:
        return 0

    outcomes = await asyncio.gather(*(sender.send(c) for c in claimed), return_exceptions=True)
    for delivery, outcome in zip(claimed, outcomes, strict=True):
        if isinstance(outcome, BaseException):
            # Left in flight: its lease runs out and it is claimed and sent again.
            logger.error("sending delivery %s failed", delivery.id, exc_info=outcome)
            continue
        await _record(outcome, delays, clock)
    return len(claimed)


async def _record(
    result: SendResult, delays: Sequence[timedelta], clock: Callable[[], datetime]
) -> None:
    try:
        async with get_sessionmaker()() as session:
            await handler.record(result, DeliverWebhooksUnitOfWork(session), clock(), delays)
            await commit_session(session)
    except Exception:
        logger.exception("recording delivery %s failed", result.delivery_id)


def is_full_batch(claimed: int, batch_size: int) -> bool:
    """Whether the pass took as many as it could, so more may be due right now."""
    return claimed >= batch_size


async def run_forever(
    sender: Sender,
    delays: Sequence[timedelta],
    stop: asyncio.Event,
    *,
    batch_size: int = handler.BATCH_SIZE,
    idle_sleep: float = 1.0,
) -> None:
    """Pass after pass until `stop` is set. A full batch goes straight to the next pass;
    otherwise the loop waits `idle_sleep` seconds (or until `stop`). An error in a pass is
    logged and the loop carries on, so a database blip doesn't end the worker."""
    while not stop.is_set():
        try:
            claimed = await run_once(sender, delays, batch_size=batch_size)
        except Exception:
            logger.exception("webhook delivery pass failed")
            claimed = 0
        if is_full_batch(claimed, batch_size):
            continue
        try:
            await asyncio.wait_for(stop.wait(), timeout=idle_sleep)
        except TimeoutError:
            pass
