"""Read side of opening one org."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.orgs.persistence.tables import organizations
from app.queries.orgs.get_org.model import OrgDetail


class SqlOrgDetailQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, org_id: uuid.UUID) -> OrgDetail | None:
        # `organizations` has no `deleted_at`, so there is nothing to filter by hand.
        stmt = select(organizations.c.id, organizations.c.name, organizations.c.slug).where(
            organizations.c.id == org_id
        )
        row = (await self._session.execute(stmt)).mappings().one_or_none()
        return OrgDetail(**row) if row is not None else None
