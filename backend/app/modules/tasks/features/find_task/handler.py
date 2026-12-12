import uuid
from dataclasses import dataclass

from app.modules.tasks.domain.task import Task
from app.modules.tasks.features.find_task.unit_of_work import FindTaskUnitOfWork


@dataclass(frozen=True)
class FindTask:
    task_id: uuid.UUID


async def handle(cmd: FindTask, uow: FindTaskUnitOfWork) -> Task | None:
    """The task with this id, or `None` if there is none (or it was deleted)."""
    return await uow.tasks.get(cmd.task_id)
