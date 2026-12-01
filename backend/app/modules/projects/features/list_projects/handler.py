import uuid
from dataclasses import dataclass

from app.modules.projects.domain.project import Project
from app.modules.projects.features.list_projects.unit_of_work import ListProjectsUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class ListProjects:
    org_id: uuid.UUID
    cursor: str
    limit: int


async def handle(
    cmd: ListProjects, actor: Actor, uow: ListProjectsUnitOfWork
) -> tuple[list[Project], str]:
    """One page of the org's projects, alphabetical by key, and the next page's cursor.

    The cursor is `""` on the last page.
    """
    await authorize(uow, actor, Action.ORG_READ, org_id=cmd.org_id)
    return await uow.projects.list_for_org(cmd.org_id, limit=cmd.limit, cursor=cmd.cursor or None)
