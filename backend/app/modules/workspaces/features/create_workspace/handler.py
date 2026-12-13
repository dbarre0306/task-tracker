from dataclasses import dataclass

from app.modules.workspaces.domain.workspace import Workspace, is_usable_slug, workspace_slug
from app.modules.workspaces.features.create_workspace.unit_of_work import CreateWorkspaceUnitOfWork
from app.shared.domain.errors import DomainValidationError


@dataclass(frozen=True)
class CreateWorkspace:
    name: str  # already trimmed by the caller


async def handle(cmd: CreateWorkspace, uow: CreateWorkspaceUnitOfWork) -> Workspace:
    """Create the workspace, unless its name has too few letters or another workspace's name
    reads the same once spaces, case and accents are ignored ("Blue Harbor" vs "blueharbor")."""
    slug = workspace_slug(cmd.name)
    if not is_usable_slug(slug):
        raise DomainValidationError(
            "workspace_name_invalid", "A workspace name needs at least three letters or digits."
        )
    if await uow.workspaces.get_by_slug(slug) is not None:
        raise DomainValidationError("workspace_taken", "That workspace name is already taken.")
    workspace = Workspace(name=cmd.name, slug=slug)
    await uow.workspaces.add(workspace)
    return workspace
