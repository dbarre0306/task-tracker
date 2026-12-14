from dataclasses import dataclass

from app.modules.users.domain.user import User
from app.modules.users.features.me.unit_of_work import MeUnitOfWork
from app.modules.workspaces.features.get_workspace.local_endpoint import WorkspaceDTO
from app.shared.actor import Actor
from app.shared.domain.errors import AuthError


@dataclass(frozen=True)
class Me:
    user: User
    workspace: WorkspaceDTO


async def handle(actor: Actor, uow: MeUnitOfWork) -> Me:
    """The signed-in user and the workspace they belong to."""
    user = await uow.users.get(actor.user_id)
    if user is None or not user.is_active:
        raise AuthError("invalid_auth", "Invalid or expired session.")
    workspace = await uow.get_workspace(user.workspace_id)
    if workspace is None:  # Every user has one (a foreign key); kept for the type.
        raise AuthError("invalid_auth", "Invalid or expired session.")
    return Me(user, workspace)
