import uuid
from dataclasses import dataclass

from app.modules.projects.features.lock_project.unit_of_work import LockProjectUnitOfWork
from app.shared.domain.errors import NotFound


@dataclass(frozen=True)
class LockProject:
    project_id: uuid.UUID


async def handle(cmd: LockProject, uow: LockProjectUnitOfWork) -> None:
    """Hold the project's row lock until the transaction ends.

    Writes that must not interleave within a project (such as reordering its task board) take
    this lock first, so they queue up here. It is the first lock in the order project → membership
    → tasks. A missing or deleted project is `NotFound`.
    """
    project = await uow.projects.lock(cmd.project_id)
    if project is None:
        raise NotFound("project")
