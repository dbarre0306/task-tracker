import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.webhooks.domain.webhook_delivery import DeliveryStatus, WebhookDelivery
from app.persistence.keyset import encode_cursor
from app.queries.webhooks.list_deliveries.query import SqlDeliveriesQuery
from app.shared.domain.errors import DomainValidationError
from tests.helpers.db import insert_organization, insert_webhook

pytestmark = pytest.mark.db

T0 = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)
ONE_VALUE = encode_cursor(["x"])
BAD_DATE = encode_cursor(["not-a-date", str(uuid.UUID(int=1))])


async def _webhook(session: AsyncSession, **overrides: object) -> uuid.UUID:
    org = await insert_organization(session)
    hook = await insert_webhook(session, org.id, ["task.created"], **overrides)  # type: ignore[arg-type]
    return hook.id


async def _delivery(
    session: AsyncSession, webhook_id: uuid.UUID, minutes: int, **fields: object
) -> uuid.UUID:
    delivery = WebhookDelivery(webhook_id, "task.created", {"id": "t1"}, **fields)  # type: ignore[arg-type]
    delivery.created_at = T0 + timedelta(minutes=minutes)
    session.add(delivery)
    await session.flush()
    return delivery.id


async def test_lists_a_webhooks_deliveries_newest_first(db_session: AsyncSession) -> None:
    hook = await _webhook(db_session)
    other = await _webhook(db_session)
    old = await _delivery(db_session, hook, 1)
    new = await _delivery(db_session, hook, 2)
    await _delivery(db_session, other, 3)

    items, next_cursor = await SqlDeliveriesQuery(db_session).list_for_webhook(
        hook, limit=20, cursor=None
    )

    assert [i.id for i in items] == [new, old]
    assert next_cursor == ""


async def test_items_carry_the_delivery_state(db_session: AsyncSession) -> None:
    hook = await _webhook(db_session)
    await _delivery(
        db_session,
        hook,
        0,
        status=DeliveryStatus.FAILED,
        attempts=3,
        next_attempt_at=T0,
        last_error="HTTP 500",
    )

    (item,), _ = await SqlDeliveriesQuery(db_session).list_for_webhook(hook, limit=20, cursor=None)

    assert (item.event, item.status, item.attempts, item.last_error) == (
        "task.created",
        DeliveryStatus.FAILED,
        3,
        "HTTP 500",
    )
    assert item.next_attempt_at == T0
    assert item.created_at == T0
    assert item.updated_at is not None


async def test_pages_follow_without_gaps_or_repeats_across_equal_times(
    db_session: AsyncSession,
) -> None:
    hook = await _webhook(db_session)
    ids = {await _delivery(db_session, hook, 0) for _ in range(5)}  # all the same created_at
    query = SqlDeliveriesQuery(db_session)

    seen: list[uuid.UUID] = []
    cursor: str | None = None
    for _ in range(5):
        items, next_cursor = await query.list_for_webhook(hook, limit=2, cursor=cursor)
        seen += [i.id for i in items]
        if not next_cursor:
            break
        cursor = next_cursor

    assert len(seen) == 5
    assert set(seen) == ids


@pytest.mark.parametrize("cursor", ["garbage", ONE_VALUE, BAD_DATE])
async def test_an_invalid_cursor_is_refused(db_session: AsyncSession, cursor: str) -> None:
    hook = await _webhook(db_session)

    with pytest.raises(DomainValidationError) as caught:
        await SqlDeliveriesQuery(db_session).list_for_webhook(hook, limit=20, cursor=cursor)

    assert caught.value.code == "invalid_cursor"


async def test_webhook_org_finds_a_deleted_webhook(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    hook = await insert_webhook(db_session, org.id, ["task.created"], deleted_at=T0)
    query = SqlDeliveriesQuery(db_session)

    assert await query.webhook_org(hook.id) == org.id
    assert await query.webhook_org(uuid.uuid4()) is None
