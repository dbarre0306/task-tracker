import uuid

from app.modules.projects.features.find_project.handler import FindProject, handle
from app.modules.projects.features.find_project.unit_of_work import FindProjectUnitOfWork
from app.modules.projects.shared.dto import ProjectDTO
from app.persistence.unit_of_work import UnitOfWork

__all__ = ["ProjectDTO", "find_project"]


async def find_project(uow: UnitOfWork, project_id: uuid.UUID) -> ProjectDTO | None:
    """Call from another module with the caller's unit of work; never commits."""
    project = await handle(FindProject(project_id), uow.derive(FindProjectUnitOfWork))
    return ProjectDTO.model_validate(project) if project is not None else None
