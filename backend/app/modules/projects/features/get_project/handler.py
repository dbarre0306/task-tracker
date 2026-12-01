import uuid
from dataclasses import dataclass

from app.modules.projects.domain.project import Project
from app.modules.projects.features.get_project.unit_of_work import GetProjectUnitOfWork
from app.shared.domain.errors import NotFound


@dataclass(frozen=True)
class GetProject:
    org_id: uuid.UUID
    key: str


async def handle(cmd: GetProject, uow: GetProjectUnitOfWork) -> Project:
    """The org's project with this key; `NotFound` if the org has none."""
    project = await uow.projects.get_by_key(cmd.org_id, cmd.key)
    if project is None:
        raise NotFound("project")
    return project
