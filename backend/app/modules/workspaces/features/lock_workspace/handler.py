import uuid
from dataclasses import dataclass

from app.modules.workspaces.domain.workspace import Workspace
from app.modules.workspaces.features.lock_workspace.unit_of_work import LockWorkspaceUnitOfWork


@dataclass(frozen=True)
class LockWorkspace:
    workspace_id: uuid.UUID


async def handle(cmd: LockWorkspace, uow: LockWorkspaceUnitOfWork) -> Workspace | None:
    """The workspace, row-locked until the transaction ends; None if there is no such workspace.

    `users.create` takes it before counting the workspace's people and picking a free email, so
    two creates can't both pass the cap or take the same address. It is the first lock in the
    order workspace → team → project → membership → tasks.
    """
    return await uow.workspaces.lock(cmd.workspace_id)
