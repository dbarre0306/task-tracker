from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.webhooks.domain.webhook_delivery import DeliveryStatus, WebhookDelivery
from app.modules.webhooks.persistence.repositories import (
    SqlDeliveryRepository,
    SqlWebhookRepository,
)
from tests.helpers.db import insert_organization, insert_webhook

pytestmark = pytest.mark.db


async def _states(session: AsyncSession) -> dict[str, tuple[DeliveryStatus, str | None]]:
    """Each delivery's (status, last_error), keyed by the status it was created with."""
    rows = (await session.execute(select(WebhookDelivery))).scalars()
    return {d.payload["was"]: (d.status, d.last_error) for d in rows}


async def test_cancel_pending_leaves_in_flight_and_finished_rows_alone(
    db_session: AsyncSession,
) -> None:
    org = await insert_organization(db_session)
    hook = await insert_webhook(db_session, org.id, ["task.created"])
    other = await insert_webhook(db_session, org.id, ["task.created"])
    for status in DeliveryStatus:
        db_session.add(WebhookDelivery(hook.id, "task.created", {"was": status.value}, status))
    db_session.add(WebhookDelivery(other.id, "task.created", {"was": "other"}))
    await db_session.flush()

    cancelled = await SqlDeliveryRepository(db_session).cancel_pending(hook.id, "webhook deleted")

    assert cancelled == 1
    db_session.expire_all()
    assert await _states(db_session) == {
        "pending": (DeliveryStatus.FAILED, "webhook deleted"),
        "in_flight": (DeliveryStatus.IN_FLIGHT, None),
        "succeeded": (DeliveryStatus.SUCCEEDED, None),
        "failed": (DeliveryStatus.FAILED, None),
        "other": (DeliveryStatus.PENDING, None),
    }


async def test_get_finds_a_live_webhook_but_not_a_deleted_one(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    live = await insert_webhook(db_session, org.id, ["task.created"])
    gone = await insert_webhook(
        db_session, org.id, ["task.created"], deleted_at=datetime(2026, 12, 12, tzinfo=UTC)
    )
    repo = SqlWebhookRepository(db_session)

    assert await repo.get(live.id) is live
    assert await repo.get(gone.id) is None
