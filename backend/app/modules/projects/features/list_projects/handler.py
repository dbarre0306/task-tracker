import uuid
from dataclasses import dataclass

from app.modules.projects.domain.project import Project
from app.modules.projects.features.list_projects.unit_of_work import ListProjectsUnitOfWork


@dataclass(frozen=True)
class ListProjects:
    org_id: uuid.UUID


async def handle(cmd: ListProjects, uow: ListProjectsUnitOfWork) -> list[Project]:
    """Every project of the org, alphabetical by key."""
    return await uow.projects.list_for_org(cmd.org_id)
