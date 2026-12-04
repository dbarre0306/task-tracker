import uuid

from app.modules.projects.features.lock_project.handler import LockProject, handle
from app.modules.projects.features.lock_project.unit_of_work import LockProjectUnitOfWork
from app.persistence.unit_of_work import UnitOfWork


async def lock_project(uow: UnitOfWork, project_id: uuid.UUID) -> None:
    """Call from another module with the caller's unit of work; never commits."""
    await handle(LockProject(project_id), uow.derive(LockProjectUnitOfWork))
