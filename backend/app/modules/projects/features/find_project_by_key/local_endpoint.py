import uuid

from app.modules.projects.features.find_project_by_key.handler import FindProjectByKey, handle
from app.modules.projects.features.find_project_by_key.unit_of_work import (
    FindProjectByKeyUnitOfWork,
)
from app.modules.projects.shared.dto import ProjectDTO
from app.persistence.unit_of_work import UnitOfWork

__all__ = ["ProjectDTO", "find_project_by_key"]


async def find_project_by_key(uow: UnitOfWork, team_id: uuid.UUID, key: str) -> ProjectDTO | None:
    """Call from another module with the caller's unit of work; never commits."""
    project = await handle(FindProjectByKey(team_id, key), uow.derive(FindProjectByKeyUnitOfWork))
    return ProjectDTO.model_validate(project) if project is not None else None
