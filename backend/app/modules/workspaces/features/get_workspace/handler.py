import uuid
from dataclasses import dataclass

from app.modules.workspaces.domain.workspace import Workspace
from app.modules.workspaces.features.get_workspace.unit_of_work import GetWorkspaceUnitOfWork


@dataclass(frozen=True)
class GetWorkspace:
    workspace_id: uuid.UUID


async def handle(cmd: GetWorkspace, uow: GetWorkspaceUnitOfWork) -> Workspace | None:
    """The workspace, or None if there is no such workspace."""
    return await uow.workspaces.get(cmd.workspace_id)
