from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.teams.list_my_teams import handler
from app.queries.teams.list_my_teams.schemas import TeamOut, TeamsListRequest, TeamsListResponse
from app.queries.teams.list_my_teams.unit_of_work import ListMyTeamsUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.pagination import ResponseMetadata
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "teams.list", response_model=TeamsListResponse)
async def teams_list(
    params: Annotated[TeamsListRequest, Query()],
    uow: ListMyTeamsUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TeamsListResponse:
    page = await handler.handle(handler.ListMyTeams(params.cursor, params.limit), actor, uow)
    return TeamsListResponse(
        teams=[TeamOut.model_validate(o, from_attributes=True) for o in page.teams],
        response_metadata=ResponseMetadata(next_cursor=page.next_cursor),
    )
