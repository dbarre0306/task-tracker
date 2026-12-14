"""Read side of a webhook's delivery log."""

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.webhooks.persistence.tables import webhook_deliveries, webhooks
from app.persistence.keyset import after, encode_cursor, parse_cursor
from app.queries.webhooks.list_deliveries.model import DeliveryItem
from app.shared.domain.errors import DomainValidationError


def _parse(cursor: str) -> tuple[datetime, uuid.UUID]:
    """The (created_at, id) the cursor points after, or `invalid_cursor`."""
    created_at, delivery_id = parse_cursor(cursor, str, uuid.UUID)
    try:
        return datetime.fromisoformat(created_at), delivery_id
    except ValueError as exc:
        raise DomainValidationError("invalid_cursor", "Cursor is not valid.") from exc


class SqlDeliveriesQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def webhook_team(self, webhook_id: uuid.UUID) -> uuid.UUID | None:
        # Deliberately no `webhooks.c.deleted_at` filter: a deleted webhook's log stays readable.
        stmt = select(webhooks.c.team_id).where(webhooks.c.id == webhook_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def list_for_webhook(
        self, webhook_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[DeliveryItem], str]:
        d = webhook_deliveries
        stmt = (
            select(
                d.c.id,
                d.c.event,
                d.c.status,
                d.c.attempts,
                d.c.next_attempt_at,
                d.c.last_error,
                d.c.created_at,
                d.c.updated_at,
            )
            .where(d.c.webhook_id == webhook_id)
            .order_by(d.c.created_at.desc(), d.c.id.desc())
            .limit(limit + 1)
        )
        if cursor:
            stmt = stmt.where(after([d.c.created_at, d.c.id], _parse(cursor), [True, True]))
        rows = (await self._session.execute(stmt)).mappings().all()
        page = [DeliveryItem(**row) for row in rows[:limit]]
        if len(rows) <= limit:
            return page, ""
        last = page[-1]
        return page, encode_cursor([last.created_at.isoformat(), str(last.id)])
