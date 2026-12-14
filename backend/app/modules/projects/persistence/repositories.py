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

    async def get_by_key(self, team_id: uuid.UUID, key: str) -> Project | None:
        stmt = select(Project).where(projects.c.team_id == team_id, projects.c.key == key)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def live_ids_in_team(self, team_id: uuid.UUID) -> list[uuid.UUID]:
        # Core select on the table: the soft-delete listener doesn't apply, so filter by hand.
        stmt = select(projects.c.id).where(
            projects.c.team_id == team_id, projects.c.deleted_at.is_(None)
        )
        return list((await self._session.execute(stmt)).scalars())
