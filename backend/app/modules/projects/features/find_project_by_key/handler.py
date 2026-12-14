import uuid
from dataclasses import dataclass

from app.modules.projects.domain.project import Project
from app.modules.projects.features.find_project_by_key.unit_of_work import (
    FindProjectByKeyUnitOfWork,
)


@dataclass(frozen=True)
class FindProjectByKey:
    team_id: uuid.UUID
    key: str


async def handle(cmd: FindProjectByKey, uow: FindProjectByKeyUnitOfWork) -> Project | None:
    """The team's project with this key, or `None` if it has none (or it was deleted)."""
    return await uow.projects.get_by_key(cmd.team_id, cmd.key)
