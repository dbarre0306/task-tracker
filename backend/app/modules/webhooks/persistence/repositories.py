import uuid

from sqlalchemy import any_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.webhooks.domain.webhook import Webhook
from app.modules.webhooks.domain.webhook_delivery import WebhookDelivery
from app.modules.webhooks.persistence.tables import webhooks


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


class SqlDeliveryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, delivery: WebhookDelivery) -> None:
        self._session.add(delivery)
        await self._session.flush()
