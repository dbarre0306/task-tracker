"""Read side of the org's project list.

Core selects bypass the ORM soft-delete listener, so `projects.deleted_at` is filtered by hand.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.persistence.tables import projects
from app.persistence.keyset import after, encode_cursor, parse_cursor
from app.queries.projects.list_projects.model import ProjectListItem


class SqlProjectListQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_for_org(
        self, org_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[ProjectListItem], str]:
        # Keys are unique within an org, so the key alone is a total order.
        stmt = (
            select(projects.c.id, projects.c.org_id, projects.c.key, projects.c.name)
            .where(projects.c.org_id == org_id, projects.c.deleted_at.is_(None))
            .order_by(projects.c.key)
            .limit(limit + 1)
        )
        if cursor:
            stmt = stmt.where(after([projects.c.key], parse_cursor(cursor, str), [False]))
        rows = (await self._session.execute(stmt)).mappings().all()
        page = [ProjectListItem(**row) for row in rows[:limit]]
        if len(rows) <= limit:
            return page, ""
        return page, encode_cursor([page[-1].key])
