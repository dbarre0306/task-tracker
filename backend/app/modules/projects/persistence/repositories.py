import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.domain.project import Project
from app.modules.projects.persistence.tables import projects


class SqlProjectRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, project: Project) -> None:
        self._session.add(project)
        await self._session.flush()

    async def list_for_org(self, org_id: uuid.UUID) -> list[Project]:
        stmt = select(Project).where(projects.c.org_id == org_id).order_by(projects.c.key)
        return list((await self._session.scalars(stmt)).all())
