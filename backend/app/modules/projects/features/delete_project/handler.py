import uuid
from dataclasses import dataclass
from datetime import datetime

from app.modules.projects.features.delete_project.unit_of_work import DeleteProjectUnitOfWork
from app.shared.domain.errors import NotFound


@dataclass(frozen=True)
class DeleteProject:
    org_id: uuid.UUID
    key: str
    deleted_at: datetime


async def handle(cmd: DeleteProject, uow: DeleteProjectUnitOfWork) -> None:
    """Hide the org's project with this key (the row is kept); `NotFound` if the org has none.

    Already-deleted projects are filtered out of the lookup, so they are `NotFound` too.
    """
    project = await uow.projects.get_by_key(cmd.org_id, cmd.key)
    if project is None:
        raise NotFound("project")
    project.deleted_at = cmd.deleted_at
