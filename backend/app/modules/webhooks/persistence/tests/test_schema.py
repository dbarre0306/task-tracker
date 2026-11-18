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
