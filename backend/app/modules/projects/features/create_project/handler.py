import uuid
from dataclasses import dataclass

from app.modules.projects.domain.project import Project
from app.modules.projects.features.create_project.unit_of_work import CreateProjectUnitOfWork


@dataclass(frozen=True)
class CreateProject:
    org_id: uuid.UUID
    name: str
    key: str


async def handle(cmd: CreateProject, uow: CreateProjectUnitOfWork) -> Project:
    """Create the project in the org."""
    project = Project(org_id=cmd.org_id, key=cmd.key, name=cmd.name)
    await uow.projects.add(project)
    return project
