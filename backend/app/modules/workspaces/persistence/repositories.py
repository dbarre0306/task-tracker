import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.workspaces.domain.workspace import Workspace
from app.modules.workspaces.persistence.tables import workspaces


class SqlWorkspaceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, workspace_id: uuid.UUID) -> Workspace | None:
        return await self._session.get(Workspace, workspace_id)

    async def get_by_slug(self, slug: str) -> Workspace | None:
        stmt = select(Workspace).where(workspaces.c.slug == slug)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def lock(self, workspace_id: uuid.UUID) -> Workspace | None:
        stmt = (
            select(Workspace)
            .where(workspaces.c.id == workspace_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def add(self, workspace: Workspace) -> None:
        self._session.add(workspace)
        await self._session.flush()
