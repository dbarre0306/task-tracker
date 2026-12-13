import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import text

from app.modules.webhooks.domain.claim import SendResult
from app.modules.webhooks.domain.webhook_delivery import DeliveryStatus, WebhookDelivery
from app.modules.webhooks.features.deliver_webhooks import handler
from app.modules.webhooks.features.deliver_webhooks.unit_of_work import (
    DeliverWebhooksUnitOfWork,
)
from app.modules.webhooks.persistence.repositories import SqlWebhookRepository
from app.persistence.session import commit_session, get_sessionmaker
from tests.helpers.db import insert_organization, insert_webhook

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_deliveries")]

NOW = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)
DELAYS = [timedelta(seconds=30), timedelta(minutes=2)]


async def _seed_webhook(**hook: Any) -> uuid.UUID:
    async with get_sessionmaker()() as session:
        org = await insert_organization(session)
        webhook = await insert_webhook(session, org.id, ["task.created"], **hook)
        await commit_session(session)
        return webhook.id


async def _seed_delivery(
    webhook_id: uuid.UUID, status: DeliveryStatus, attempts: int, next_attempt_at: datetime
) -> uuid.UUID:
    async with get_sessionmaker()() as session:
        delivery = WebhookDelivery(
            webhook_id,
            "task.created",
            {"id": "t1"},
            status,
            attempts=attempts,
            next_attempt_at=next_attempt_at,
        )
        session.add(delivery)
        await commit_session(session)
        return delivery.id


async def _record(result: SendResult) -> None:
    """What the worker does per result: its own session, committed."""
    async with get_sessionmaker()() as session:
        await handler.record(result, DeliverWebhooksUnitOfWork(session), NOW, DELAYS)
        await commit_session(session)


async def _webhook(webhook_id: uuid.UUID) -> Any:
    async with get_sessionmaker()() as s:
        return (
            await s.execute(
                text(
                    "SELECT is_active, disabled_at, disabled_reason, consecutive_failures"
                    " FROM webhooks WHERE id = :i"
                ),
                {"i": webhook_id},
            )
        ).one()


async def _delivery(delivery_id: uuid.UUID) -> Any:
    async with get_sessionmaker()() as s:
        return (
            await s.execute(
                text(
                    "SELECT status, attempts, next_attempt_at, last_error"
                    " FROM webhook_deliveries WHERE id = :i"
                ),
                {"i": delivery_id},
            )
        ).one()


async def test_concurrent_exhausted_deliveries_count_each_and_disable_once() -> None:
    webhook_id = await _seed_webhook(consecutive_failures=1)
    lease = NOW + timedelta(minutes=1)
    first, second = [
        await _seed_delivery(webhook_id, DeliveryStatus.IN_FLIGHT, 2, lease) for _ in range(2)
    ]
    waiting = await _seed_delivery(webhook_id, DeliveryStatus.PENDING, 0, NOW + timedelta(hours=1))

    await asyncio.gather(
        _record(SendResult(first, lease, ok=False, error="HTTP 500")),
        _record(SendResult(second, lease, ok=False, error="HTTP 500")),
    )

    hook = await _webhook(webhook_id)
    assert hook.consecutive_failures == 3
    assert hook.is_active is False
    assert hook.disabled_reason == "3 deliveries in a row failed"
    assert hook.disabled_at == NOW
    assert (await _delivery(first)).status == "failed"
    assert (await _delivery(second)).status == "failed"
    cancelled = await _delivery(waiting)
    assert (cancelled.status, cancelled.last_error) == ("failed", "webhook disabled")


async def test_a_claimed_lease_matches_after_the_round_trip() -> None:
    """The lease written by the claim and read back by `record` compare equal, so a result
    for the worker's own claim is never mistaken for a stale one."""
    webhook_id = await _seed_webhook(consecutive_failures=2)
    delivery_id = await _seed_delivery(
        webhook_id, DeliveryStatus.PENDING, 0, NOW - timedelta(seconds=1)
    )
    async with get_sessionmaker()() as session:
        (claimed,) = await handler.claim(DeliverWebhooksUnitOfWork(session), NOW)
        await commit_session(session)

    await _record(SendResult(claimed.id, claimed.lease_until, ok=True, error=None))

    row = await _delivery(delivery_id)
    assert (row.status, row.attempts) == ("succeeded", 1)
    assert (await _webhook(webhook_id)).consecutive_failures == 0


async def test_a_stale_result_leaves_the_row_alone() -> None:
    webhook_id = await _seed_webhook()
    newer_lease = NOW + timedelta(minutes=3)
    delivery_id = await _seed_delivery(webhook_id, DeliveryStatus.IN_FLIGHT, 1, newer_lease)

    await _record(SendResult(delivery_id, NOW + timedelta(minutes=1), ok=False, error="late"))

    row = await _delivery(delivery_id)
    assert (row.status, row.attempts, row.next_attempt_at) == ("in_flight", 1, newer_lease)


async def test_a_retryable_failure_is_scheduled() -> None:
    webhook_id = await _seed_webhook()
    lease = NOW + timedelta(minutes=1)
    delivery_id = await _seed_delivery(webhook_id, DeliveryStatus.IN_FLIGHT, 0, lease)

    await _record(SendResult(delivery_id, lease, ok=False, error="HTTP 503"))

    row = await _delivery(delivery_id)
    assert (row.status, row.attempts, row.last_error) == ("pending", 1, "HTTP 503")
    assert row.next_attempt_at == NOW + timedelta(seconds=30)


async def test_disable_skips_a_deleted_or_already_disabled_webhook() -> None:
    deleted = await _seed_webhook(deleted_at=NOW)
    off = await _seed_webhook(is_active=False)
    on = await _seed_webhook()
    async with get_sessionmaker()() as session:
        repo = SqlWebhookRepository(session)
        assert await repo.disable(deleted, NOW, "x") is False
        assert await repo.disable(off, NOW, "x") is False
        assert await repo.disable(on, NOW, "x") is True
        await session.rollback()


async def test_count_failure_returns_the_new_count_and_reset_clears_it() -> None:
    webhook_id = await _seed_webhook(consecutive_failures=1)
    async with get_sessionmaker()() as session:
        repo = SqlWebhookRepository(session)
        assert await repo.count_failure(webhook_id) == 2
        assert await repo.count_failure(webhook_id) == 3
        await repo.reset_failures(webhook_id)
        await commit_session(session)

    assert (await _webhook(webhook_id)).consecutive_failures == 0
