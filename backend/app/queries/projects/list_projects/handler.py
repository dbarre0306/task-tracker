import uuid
from dataclasses import dataclass

from app.queries.projects.list_projects.model import ProjectListItem
from app.queries.projects.list_projects.unit_of_work import ListProjectsUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class ListProjects:
    org_id: uuid.UUID
    cursor: str
    limit: int


@dataclass(frozen=True)
class ProjectPage:
    projects: list[ProjectListItem]
    next_cursor: str


async def handle(cmd: ListProjects, actor: Actor, uow: ListProjectsUnitOfWork) -> ProjectPage:
    """One page of the org's projects, alphabetical by key, and the next page's cursor.

    Anyone in the org may list. The cursor is `""` on the last page.
    """
    await authorize(uow, actor, Action.ORG_READ, org_id=cmd.org_id)
    projects, next_cursor = await uow.project_list.list_for_org(
        cmd.org_id, limit=cmd.limit, cursor=cmd.cursor or None
    )
    return ProjectPage(projects, next_cursor)
