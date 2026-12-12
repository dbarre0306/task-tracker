from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.webhooks.domain.webhook import Webhook
from app.modules.webhooks.domain.webhook_delivery import DeliveryStatus, WebhookDelivery
from tests.helpers.db import insert_organization, insert_webhook

pytestmark = pytest.mark.db


async def test_webhook_round_trips_event_list(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    hook = await insert_webhook(db_session, org.id, ["task.created", "task.updated"])
    db_session.expunge(hook)

    stored = (await db_session.execute(select(Webhook))).scalar_one()

    assert stored.events == ["task.created", "task.updated"]
    assert stored.is_active is True


async def test_delivery_defaults(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    hook = await insert_webhook(db_session, org.id, ["task.created"])
    delivery = WebhookDelivery(hook.id, "task.created", {"id": 1})
    db_session.add(delivery)
    await db_session.flush()
    db_session.expunge(delivery)

    stored = (await db_session.execute(select(WebhookDelivery))).scalar_one()

    assert stored.status is DeliveryStatus.PENDING
    assert stored.attempts == 0
    assert stored.next_attempt_at is not None
    assert stored.last_error is None
    assert stored.payload == {"id": 1}


async def test_webhook_lifecycle_columns_default_to_live_and_clean(
    db_session: AsyncSession,
) -> None:
    org = await insert_organization(db_session)
    hook = await insert_webhook(db_session, org.id, ["task.created"])
    db_session.expunge(hook)

    stored = (await db_session.execute(select(Webhook))).scalar_one()

    assert stored.consecutive_failures == 0
    assert (stored.deleted_at, stored.disabled_at, stored.disabled_reason) == (None, None, None)


async def test_webhook_lifecycle_columns_round_trip(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    now = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)
    hook = await insert_webhook(
        db_session,
        org.id,
        ["task.created"],
        is_active=False,
        disabled_at=now,
        disabled_reason="3 deliveries in a row failed",
        consecutive_failures=3,
    )
    db_session.expunge(hook)

    stored = (
        await db_session.execute(select(Webhook).execution_options(include_deleted=True))
    ).scalar_one()

    assert (stored.disabled_at, stored.disabled_reason) == (now, "3 deliveries in a row failed")
    assert stored.consecutive_failures == 3
