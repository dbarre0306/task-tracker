import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.domain.project import Project
from app.modules.projects.persistence.tables import projects
from app.persistence.keyset import after, encode_cursor, parse_cursor


class SqlProjectRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, project: Project) -> None:
        self._session.add(project)
        await self._session.flush()

    async def get(self, project_id: uuid.UUID) -> Project | None:
        stmt = select(Project).where(projects.c.id == project_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def lock(self, project_id: uuid.UUID) -> Project | None:
        stmt = (
            select(Project)
            .where(projects.c.id == project_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def get_by_key(self, org_id: uuid.UUID, key: str) -> Project | None:
        stmt = select(Project).where(projects.c.org_id == org_id, projects.c.key == key)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def list_for_org(
        self, org_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[Project], str]:
        # Keys are unique within an org, so the key alone is a total order.
        stmt = (
            select(Project)
            .where(projects.c.org_id == org_id)
            .order_by(projects.c.key)
            .limit(limit + 1)
        )
        if cursor:
            stmt = stmt.where(after([projects.c.key], parse_cursor(cursor, str), [False]))
        rows = list((await self._session.scalars(stmt)).all())
        page = rows[:limit]
        if len(rows) <= limit:
            return page, ""
        return page, encode_cursor([page[-1].key])
