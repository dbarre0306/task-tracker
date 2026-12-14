import uuid
from dataclasses import dataclass

from app.queries.projects.get_project.model import ProjectDetail
from app.queries.projects.get_project.unit_of_work import GetProjectUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class GetProject:
    team_id: uuid.UUID
    key: str


async def handle(cmd: GetProject, actor: Actor, uow: GetProjectUnitOfWork) -> ProjectDetail:
    """The team's project with this key, for anyone in the team; `NotFound` if the team has none."""
    await uow.authorize(actor, Action.TEAM_READ, team_id=cmd.team_id)
    project = await uow.project_detail.get_by_key(cmd.team_id, cmd.key)
    if project is None:
        raise NotFound("project")
    return project
