from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.domain.project import Project


class SqlProjectRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, project: Project) -> None:
        self._session.add(project)
        await self._session.flush()
