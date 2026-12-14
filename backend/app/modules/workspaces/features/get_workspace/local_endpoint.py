import uuid

from app.modules.workspaces.features.get_workspace.handler import GetWorkspace, handle
from app.modules.workspaces.features.get_workspace.unit_of_work import GetWorkspaceUnitOfWork
from app.modules.workspaces.shared.dto import WorkspaceDTO
from app.persistence.unit_of_work import UnitOfWork

__all__ = ["WorkspaceDTO", "get_workspace"]


async def get_workspace(uow: UnitOfWork, workspace_id: uuid.UUID) -> WorkspaceDTO | None:
    """The workspace, read in the caller's transaction; None if there is none."""
    workspace = await handle(GetWorkspace(workspace_id), uow.derive(GetWorkspaceUnitOfWork))
    return WorkspaceDTO.model_validate(workspace) if workspace is not None else None
