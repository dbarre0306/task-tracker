import uuid

from app.modules.tasks.features.find_task.handler import FindTask, handle
from app.modules.tasks.features.find_task.unit_of_work import FindTaskUnitOfWork
from app.modules.tasks.shared.dto import TaskDTO
from app.persistence.unit_of_work import UnitOfWork

__all__ = ["TaskDTO", "find_task"]


async def find_task(uow: UnitOfWork, task_id: uuid.UUID) -> TaskDTO | None:
    """Call from another module with the caller's unit of work; never commits."""
    task = await handle(FindTask(task_id), uow.derive(FindTaskUnitOfWork))
    return TaskDTO.model_validate(task) if task is not None else None
