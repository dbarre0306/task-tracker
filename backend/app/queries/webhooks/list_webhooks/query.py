"""Read side of the team's webhook list. Deleted webhooks are filtered by hand: a Core select
skips the ORM soft-delete listener."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.webhooks.persistence.tables import webhooks
from app.queries.webhooks.list_webhooks.model import WebhookListItem


class SqlWebhookListQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_for_team(
        self, team_id: uuid.UUID, *, limit: int
    ) -> tuple[list[WebhookListItem], bool]:
        stmt = (
            select(
                webhooks.c.id,
                webhooks.c.url,
                webhooks.c.events,
                webhooks.c.is_active,
                webhooks.c.disabled_at,
                webhooks.c.disabled_reason,
                webhooks.c.consecutive_failures,
                webhooks.c.created_at,
            )
            .where(webhooks.c.team_id == team_id, webhooks.c.deleted_at.is_(None))
            .order_by(webhooks.c.created_at, webhooks.c.id)
            .limit(limit + 1)
        )
        rows = (await self._session.execute(stmt)).mappings().all()
        return [WebhookListItem(**row) for row in rows[:limit]], len(rows) > limit
