import uuid
from datetime import datetime

from sqlalchemy import any_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.webhooks.domain.claim import DueDelivery
from app.modules.webhooks.domain.webhook import Webhook
from app.modules.webhooks.domain.webhook_delivery import DeliveryStatus, WebhookDelivery
from app.modules.webhooks.persistence.tables import webhook_deliveries, webhooks


class SqlWebhookRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def active_for_event(self, team_id: uuid.UUID, event: str) -> list[Webhook]:
        stmt = (
            select(Webhook)
            .where(
                webhooks.c.team_id == team_id,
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

    async def reset_failures(self, webhook_id: uuid.UUID) -> None:
        stmt = (
            update(webhooks)
            .where(webhooks.c.id == webhook_id, webhooks.c.consecutive_failures != 0)
            .values(consecutive_failures=0)
        )
        await self._session.execute(stmt)

    async def count_failure(self, webhook_id: uuid.UUID) -> int:
        # One statement, not read-then-write: concurrent failures queue on the row lock and
        # each sees the count the one before it left.
        stmt = (
            update(webhooks)
            .where(webhooks.c.id == webhook_id)
            .values(consecutive_failures=webhooks.c.consecutive_failures + 1)
            .returning(webhooks.c.consecutive_failures)
        )
        failures: int = (await self._session.execute(stmt)).scalar_one()
        return failures

    async def disable(self, webhook_id: uuid.UUID, now: datetime, reason: str) -> bool:
        stmt = (
            update(webhooks)
            .where(
                webhooks.c.id == webhook_id,
                webhooks.c.is_active.is_(True),
                webhooks.c.deleted_at.is_(None),
            )
            .values(is_active=False, disabled_at=now, disabled_reason=reason)
        )
        result = await self._session.execute(stmt)
        return result.rowcount == 1  # type: ignore[attr-defined, no-any-return]


class SqlDeliveryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, delivery: WebhookDelivery) -> None:
        self._session.add(delivery)
        await self._session.flush()

    async def lock(self, delivery_id: uuid.UUID) -> WebhookDelivery | None:
        stmt = (
            select(WebhookDelivery)
            .where(webhook_deliveries.c.id == delivery_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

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

    async def lock_due(self, now: datetime, limit: int) -> list[DueDelivery]:
        d, w = webhook_deliveries, webhooks
        stmt = (
            select(
                d.c.id,
                d.c.webhook_id,
                d.c.event,
                d.c.payload,
                d.c.created_at,
                w.c.url,
                w.c.secret,
                w.c.is_active.label("webhook_active"),
                w.c.deleted_at.is_not(None).label("webhook_deleted"),
            )
            .join(w, w.c.id == d.c.webhook_id)
            .where(
                d.c.status.in_([DeliveryStatus.PENDING, DeliveryStatus.IN_FLIGHT]),
                d.c.next_attempt_at <= now,
            )
            .order_by(d.c.next_attempt_at, d.c.id)
            .limit(limit)
            # Lock only the deliveries: workers handling one webhook's rows don't queue up.
            .with_for_update(of=d, skip_locked=True)
        )
        rows = (await self._session.execute(stmt)).mappings().all()
        return [DueDelivery(**row) for row in rows]

    async def start_attempts(self, ids: list[uuid.UUID], lease_until: datetime) -> None:
        stmt = (
            update(webhook_deliveries)
            .where(webhook_deliveries.c.id.in_(ids))
            .values(status=DeliveryStatus.IN_FLIGHT, next_attempt_at=lease_until)
        )
        await self._session.execute(stmt)

    async def fail_unsent(self, ids: list[uuid.UUID], reason: str) -> None:
        stmt = (
            update(webhook_deliveries)
            .where(webhook_deliveries.c.id.in_(ids))
            .values(status=DeliveryStatus.FAILED, last_error=reason)
        )
        await self._session.execute(stmt)
