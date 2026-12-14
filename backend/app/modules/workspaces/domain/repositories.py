import uuid
from typing import Protocol

from app.modules.workspaces.domain.workspace import Workspace


class WorkspaceRepository(Protocol):
    async def get(self, workspace_id: uuid.UUID) -> Workspace | None: ...

    async def get_by_slug(self, slug: str) -> Workspace | None: ...

    async def add(self, workspace: Workspace) -> None:
        """Persist the workspace so users and teams that belong to it can follow."""
        ...

    async def lock(self, workspace_id: uuid.UUID) -> Workspace | None:
        """The workspace, row-locked until this transaction ends; None if there is none.

        For a rule about the workspace as a whole, like the cap on its people: writes that take
        this lock first queue up, so each sees the ones before it. It comes before every other
        lock (workspace → team → project → membership → tasks).
        """
        ...
