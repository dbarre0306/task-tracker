"""Read side of opening one project by its key.

Core selects bypass the ORM soft-delete listener, so `projects.deleted_at` is filtered by hand.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.persistence.tables import projects
from app.queries.projects.get_project.model import ProjectDetail


class SqlProjectDetailQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_key(self, org_id: uuid.UUID, key: str) -> ProjectDetail | None:
        stmt = select(projects.c.id, projects.c.org_id, projects.c.key, projects.c.name).where(
            projects.c.org_id == org_id,
            projects.c.key == key,
            projects.c.deleted_at.is_(None),
        )
        row = (await self._session.execute(stmt)).mappings().one_or_none()
        return ProjectDetail(**row) if row is not None else None
