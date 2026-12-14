import uuid
from dataclasses import dataclass

from app.modules.projects.features.list_project_ids.unit_of_work import ListProjectIdsUnitOfWork


@dataclass(frozen=True)
class ListProjectIds:
    team_id: uuid.UUID


async def handle(cmd: ListProjectIds, uow: ListProjectIdsUnitOfWork) -> list[uuid.UUID]:
    """The ids of the team's projects that are not deleted (none for an unknown team)."""
    return await uow.projects.live_ids_in_team(cmd.team_id)
