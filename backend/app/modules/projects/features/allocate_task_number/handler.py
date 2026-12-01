import uuid
from dataclasses import dataclass

from app.modules.projects.features.allocate_task_number.unit_of_work import (
    AllocateTaskNumberUnitOfWork,
)
from app.shared.domain.errors import NotFound


@dataclass(frozen=True)
class AllocateTaskNumber:
    project_id: uuid.UUID


async def handle(cmd: AllocateTaskNumber, uow: AllocateTaskNumberUnitOfWork) -> int:
    """Take the project's next task number.

    The project row is locked until the transaction ends, so tasks created at the same moment
    queue up here and each gets its own number, with none skipped.
    """
    project = await uow.projects.lock(cmd.project_id)
    if project is None:
        raise NotFound("project")
    return project.allocate_task_number()
