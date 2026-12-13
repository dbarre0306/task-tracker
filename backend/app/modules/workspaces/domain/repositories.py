from typing import Protocol

from app.modules.workspaces.domain.workspace import Workspace


class WorkspaceRepository(Protocol):
    async def get_by_slug(self, slug: str) -> Workspace | None: ...

    async def add(self, workspace: Workspace) -> None:
        """Persist the workspace so users and orgs that belong to it can follow."""
        ...
