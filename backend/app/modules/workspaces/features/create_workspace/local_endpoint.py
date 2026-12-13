from app.modules.workspaces.features.create_workspace.handler import CreateWorkspace, handle
from app.modules.workspaces.features.create_workspace.unit_of_work import CreateWorkspaceUnitOfWork
from app.modules.workspaces.shared.dto import WorkspaceDTO
from app.persistence.unit_of_work import UnitOfWork

__all__ = ["WorkspaceDTO", "create_workspace"]


async def create_workspace(uow: UnitOfWork, name: str) -> WorkspaceDTO:
    """Add and flush a workspace in the caller's transaction; never commits. Raises
    `workspace_taken` or `workspace_name_invalid`."""
    workspace = await handle(CreateWorkspace(name), uow.derive(CreateWorkspaceUnitOfWork))
    return WorkspaceDTO.model_validate(workspace)
