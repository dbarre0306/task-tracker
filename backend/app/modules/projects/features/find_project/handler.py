import uuid
from dataclasses import dataclass

from app.modules.projects.domain.project import Project
from app.modules.projects.features.find_project.unit_of_work import FindProjectUnitOfWork


@dataclass(frozen=True)
class FindProject:
    project_id: uuid.UUID


async def handle(cmd: FindProject, uow: FindProjectUnitOfWork) -> Project | None:
    """The project with this id, or `None` if there is none (or it was deleted)."""
    return await uow.projects.get(cmd.project_id)
