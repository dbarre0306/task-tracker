"""Read side of the caller's org list: memberships joined to the orgs they are in."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.orgs.persistence.tables import memberships, organizations
from app.persistence.keyset import after, encode_cursor, parse_cursor
from app.queries.orgs.list_my_orgs.model import OrgListItem


class SqlMyOrgsQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_for_user(
        self, user_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[OrgListItem], str]:
        # Neither table has `deleted_at`, so there is nothing to filter by hand. Names are not
        # unique, so the id breaks ties and no org is skipped or repeated between pages.
        stmt = (
            select(
                organizations.c.id, organizations.c.name, organizations.c.slug, memberships.c.role
            )
            .select_from(
                organizations.join(memberships, memberships.c.org_id == organizations.c.id)
            )
            .where(memberships.c.user_id == user_id)
            .order_by(organizations.c.name, organizations.c.id)
            .limit(limit + 1)
        )
        if cursor:
            name, org_id = parse_cursor(cursor, str, uuid.UUID)
            stmt = stmt.where(
                after([organizations.c.name, organizations.c.id], [name, org_id], [False, False])
            )
        rows = (await self._session.execute(stmt)).mappings().all()
        page = [OrgListItem(**row) for row in rows[:limit]]
        if len(rows) <= limit:
            return page, ""
        last = page[-1]
        return page, encode_cursor([last.name, str(last.id)])
