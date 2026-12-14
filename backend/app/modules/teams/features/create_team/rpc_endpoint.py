from fastapi import APIRouter, Depends

from app.modules.teams.features.create_team import handler
from app.modules.teams.features.create_team.schemas import TeamsCreateRequest, TeamsCreateResponse
from app.modules.teams.features.create_team.unit_of_work import CreateTeamUnitOfWork, get_uow
from app.modules.teams.shared.schemas import TeamOut
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "teams.create", response_model=TeamsCreateResponse)
async def teams_create(
    body: TeamsCreateRequest,
    uow: CreateTeamUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TeamsCreateResponse:
    result = await handler.handle(handler.CreateTeam(body.name, body.slug), actor, uow)
    team = result.team
    return TeamsCreateResponse(
        team=TeamOut(id=team.id, name=team.name, slug=team.slug, role=result.role)
    )
