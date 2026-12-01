import uuid

from app.modules.projects.features.allocate_task_number.handler import AllocateTaskNumber, handle
from app.modules.projects.features.allocate_task_number.unit_of_work import (
    AllocateTaskNumberUnitOfWork,
)
from app.persistence.unit_of_work import UnitOfWork


async def allocate_task_number(uow: UnitOfWork, project_id: uuid.UUID) -> int:
    """Call from another module with the caller's unit of work; never commits."""
    return await handle(AllocateTaskNumber(project_id), uow.derive(AllocateTaskNumberUnitOfWork))
