import uuid

from app.modules.workspaces.features.lock_workspace.handler import LockWorkspace, handle
from app.modules.workspaces.features.lock_workspace.unit_of_work import LockWorkspaceUnitOfWork
from app.modules.workspaces.shared.dto import WorkspaceDTO
from app.persistence.unit_of_work import UnitOfWork

__all__ = ["WorkspaceDTO", "lock_workspace"]


async def lock_workspace(uow: UnitOfWork, workspace_id: uuid.UUID) -> WorkspaceDTO | None:
    """Row-lock the workspace in the caller's transaction and return it; never commits."""
    workspace = await handle(LockWorkspace(workspace_id), uow.derive(LockWorkspaceUnitOfWork))
    return WorkspaceDTO.model_validate(workspace) if workspace is not None else None
