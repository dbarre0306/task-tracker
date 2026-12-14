import uuid
from dataclasses import dataclass

from app.queries.projects.list_projects.model import ProjectListItem, ProjectSort, SortDirection
from app.queries.projects.list_projects.unit_of_work import ListProjectsUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class ListProjects:
    team_id: uuid.UUID
    search: str
    sort: ProjectSort
    direction: SortDirection
    limit: int


@dataclass(frozen=True)
class ProjectPage:
    projects: list[ProjectListItem]
    has_more: bool


async def handle(cmd: ListProjects, actor: Actor, uow: ListProjectsUnitOfWork) -> ProjectPage:
    """The team's first `limit` projects that match the search, in order.

    Anyone in the team may list. `has_more` says whether more projects follow.
    """
    await uow.authorize(actor, Action.TEAM_READ, team_id=cmd.team_id)
    projects, has_more = await uow.project_list.list_for_team(
        cmd.team_id, text=cmd.search, sort=cmd.sort, direction=cmd.direction, limit=cmd.limit
    )
    return ProjectPage(projects, has_more)
