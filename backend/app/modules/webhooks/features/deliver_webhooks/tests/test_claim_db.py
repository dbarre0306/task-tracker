import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.webhooks.domain.webhook_delivery import DeliveryStatus, WebhookDelivery
from app.modules.webhooks.persistence.repositories import SqlDeliveryRepository
from app.persistence.session import commit_session, get_sessionmaker
from tests.helpers.db import insert_organization, insert_webhook

pytestmark = [pytest.mark.db, pytest.mark.usefixtures("purge_committed_deliveries")]

NOW = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)


async def _seed(*rows: tuple[DeliveryStatus, datetime], **hook: Any) -> list[uuid.UUID]:
    """Commit one webhook and a delivery per (status, next_attempt_at); returns their ids."""
    async with get_sessionmaker()() as session:
        org = await insert_organization(session)
        webhook = await insert_webhook(session, org.id, ["task.created"], **hook)
        ids: list[uuid.UUID] = []
        for status, next_attempt_at in rows:
            delivery = WebhookDelivery(
                webhook.id, "task.created", {"n": len(ids)}, status, next_attempt_at=next_attempt_at
            )
            session.add(delivery)
            ids.append(delivery.id)
        await session.flush()
        await commit_session(session)
        return ids


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    async with get_sessionmaker()() as s:
        yield s
        await s.rollback()


async def _status(delivery_id: uuid.UUID) -> tuple[str, datetime, str | None]:
    async with get_sessionmaker()() as s:
        row = (
            await s.execute(
                text(
                    "SELECT status, next_attempt_at, last_error FROM webhook_deliveries"
                    " WHERE id = :i"
                ),
                {"i": delivery_id},
            )
        ).one()
        return row.status, row.next_attempt_at, row.last_error


async def test_two_concurrent_claims_never_share_a_row() -> None:
    due = NOW - timedelta(seconds=1)
    ids = await _seed(*[(DeliveryStatus.PENDING, due)] * 5)
    maker = get_sessionmaker()
    async with maker() as first, maker() as second:
        mine = await SqlDeliveryRepository(first).lock_due(NOW, 3)  # still open: rows locked
        theirs = await SqlDeliveryRepository(second).lock_due(NOW, 10)
        await first.rollback()
        await second.rollback()

    assert len(mine) == 3
    assert len(theirs) == 2
    assert {d.id for d in mine} | {d.id for d in theirs} == set(ids)


async def test_rows_not_yet_due_are_not_claimed(session: AsyncSession) -> None:
    (later,) = await _seed((DeliveryStatus.PENDING, NOW + timedelta(seconds=1)))

    assert await SqlDeliveryRepository(session).lock_due(NOW, 10) == []
    assert later


async def test_finished_rows_are_not_claimed(session: AsyncSession) -> None:
    past = NOW - timedelta(minutes=1)
    await _seed((DeliveryStatus.SUCCEEDED, past), (DeliveryStatus.FAILED, past))

    assert await SqlDeliveryRepository(session).lock_due(NOW, 10) == []


async def test_an_expired_lease_is_claimed_again(session: AsyncSession) -> None:
    (stuck,) = await _seed((DeliveryStatus.IN_FLIGHT, NOW - timedelta(seconds=1)))

    (due,) = await SqlDeliveryRepository(session).lock_due(NOW, 10)

    assert due.id == stuck


async def test_a_live_lease_is_not_claimed(session: AsyncSession) -> None:
    await _seed((DeliveryStatus.IN_FLIGHT, NOW + timedelta(minutes=1)))

    assert await SqlDeliveryRepository(session).lock_due(NOW, 10) == []


async def test_claim_orders_by_next_attempt_and_respects_the_limit(session: AsyncSession) -> None:
    late, early, middle = await _seed(
        (DeliveryStatus.PENDING, NOW - timedelta(seconds=1)),
        (DeliveryStatus.PENDING, NOW - timedelta(seconds=30)),
        (DeliveryStatus.PENDING, NOW - timedelta(seconds=10)),
    )

    due = await SqlDeliveryRepository(session).lock_due(NOW, 2)

    assert [d.id for d in due] == [early, middle]


async def test_due_rows_carry_the_webhook_and_its_state(session: AsyncSession) -> None:
    (row,) = await _seed(
        (DeliveryStatus.PENDING, NOW - timedelta(seconds=1)), is_active=False, deleted_at=NOW
    )

    (due,) = await SqlDeliveryRepository(session).lock_due(NOW, 10)

    assert (due.id, due.event, due.payload) == (row, "task.created", {"n": 0})
    assert (due.url, due.secret) == ("https://example.test/hook", "s3cret")
    assert (due.webhook_active, due.webhook_deleted) == (False, True)
    assert due.created_at is not None


async def test_start_attempts_marks_in_flight_until_the_lease_ends() -> None:
    a, b = await _seed(*[(DeliveryStatus.PENDING, NOW - timedelta(seconds=1))] * 2)
    lease_until = NOW + timedelta(minutes=2)
    async with get_sessionmaker()() as s:
        await SqlDeliveryRepository(s).start_attempts([a], lease_until)
        await commit_session(s)

    assert await _status(a) == ("in_flight", lease_until, None)
    assert (await _status(b))[0] == "pending"


async def test_fail_unsent_fails_with_the_reason() -> None:
    (a,) = await _seed((DeliveryStatus.PENDING, NOW - timedelta(seconds=1)))
    async with get_sessionmaker()() as s:
        await SqlDeliveryRepository(s).fail_unsent([a], "webhook disabled")
        await commit_session(s)

    status, _, last_error = await _status(a)
    assert (status, last_error) == ("failed", "webhook disabled")
