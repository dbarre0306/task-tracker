import uuid
from dataclasses import dataclass

from app.queries.teams.get_team.model import TeamDetail
from app.queries.teams.get_team.unit_of_work import GetTeamUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class GetTeam:
    team_id: uuid.UUID


async def handle(cmd: GetTeam, actor: Actor, uow: GetTeamUnitOfWork) -> TeamDetail:
    """The team, if the actor may read it."""
    await uow.authorize(actor, Action.TEAM_READ, team_id=cmd.team_id)
    team = await uow.team_detail.get(cmd.team_id)
    if team is None:
        raise NotFound("team")
    return team
