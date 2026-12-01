import uuid
from dataclasses import dataclass

from app.modules.projects.domain.project import Project
from app.modules.projects.features.rename_project.unit_of_work import RenameProjectUnitOfWork
from app.shared.domain.errors import NotFound


@dataclass(frozen=True)
class RenameProject:
    org_id: uuid.UUID
    key: str
    name: str


async def handle(cmd: RenameProject, uow: RenameProjectUnitOfWork) -> Project:
    """Give the org's project with this key a new name; `NotFound` if the org has none."""
    project = await uow.projects.get_by_key(cmd.org_id, cmd.key)
    if project is None:
        raise NotFound("project")
    project.name = cmd.name
    return project
