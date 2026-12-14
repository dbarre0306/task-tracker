from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.teams.get_team import handler
from app.queries.teams.get_team.schemas import TeamInfo, TeamsInfoRequest, TeamsInfoResponse
from app.queries.teams.get_team.unit_of_work import GetTeamUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "teams.info", response_model=TeamsInfoResponse)
async def teams_info(
    params: Annotated[TeamsInfoRequest, Query()],
    uow: GetTeamUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TeamsInfoResponse:
    team = await handler.handle(handler.GetTeam(params.team_id), actor, uow)
    return TeamsInfoResponse(team=TeamInfo.model_validate(team, from_attributes=True))
