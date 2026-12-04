import uuid
from dataclasses import dataclass

from app.modules.projects.features.list_project_ids.unit_of_work import ListProjectIdsUnitOfWork


@dataclass(frozen=True)
class ListProjectIds:
    org_id: uuid.UUID


async def handle(cmd: ListProjectIds, uow: ListProjectIdsUnitOfWork) -> list[uuid.UUID]:
    """The ids of the org's projects that are not deleted (none for an unknown org)."""
    return await uow.projects.live_ids_in_org(cmd.org_id)
