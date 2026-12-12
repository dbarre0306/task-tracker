import uuid

from sqlalchemy import any_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.webhooks.domain.webhook import Webhook
from app.modules.webhooks.domain.webhook_delivery import DeliveryStatus, WebhookDelivery
from app.modules.webhooks.persistence.tables import webhook_deliveries, webhooks


class SqlWebhookRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def active_for_event(self, org_id: uuid.UUID, event: str) -> list[Webhook]:
        stmt = (
            select(Webhook)
            .where(
                webhooks.c.org_id == org_id,
                webhooks.c.is_active.is_(True),
                any_(webhooks.c.events) == event,
            )
            .order_by(webhooks.c.id)
        )
        return list((await self._session.execute(stmt)).scalars())

    async def add(self, hook: Webhook) -> None:
        self._session.add(hook)
        await self._session.flush()

    async def get(self, webhook_id: uuid.UUID) -> Webhook | None:
        stmt = select(Webhook).where(webhooks.c.id == webhook_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()


class SqlDeliveryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, delivery: WebhookDelivery) -> None:
        self._session.add(delivery)
        await self._session.flush()

    async def cancel_pending(self, webhook_id: uuid.UUID, reason: str) -> int:
        stmt = (
            update(webhook_deliveries)
            .where(
                webhook_deliveries.c.webhook_id == webhook_id,
                webhook_deliveries.c.status == DeliveryStatus.PENDING,
            )
            .values(status=DeliveryStatus.FAILED, last_error=reason)
        )
        result = await self._session.execute(stmt)
        return result.rowcount  # type: ignore[attr-defined, no-any-return]
