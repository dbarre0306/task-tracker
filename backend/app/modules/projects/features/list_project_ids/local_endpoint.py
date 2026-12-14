import uuid

from app.modules.projects.features.list_project_ids.handler import ListProjectIds, handle
from app.modules.projects.features.list_project_ids.unit_of_work import ListProjectIdsUnitOfWork
from app.persistence.unit_of_work import UnitOfWork


async def list_project_ids(uow: UnitOfWork, team_id: uuid.UUID) -> list[uuid.UUID]:
    """Call from another module with the caller's unit of work; never commits."""
    return await handle(ListProjectIds(team_id), uow.derive(ListProjectIdsUnitOfWork))
