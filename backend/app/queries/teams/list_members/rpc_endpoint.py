from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.teams.list_members import handler
from app.queries.teams.list_members.schemas import (
    TeamMemberOut,
    TeamsListMembersRequest,
    TeamsListMembersResponse,
)
from app.queries.teams.list_members.unit_of_work import ListMembersUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "teams.listMembers", response_model=TeamsListMembersResponse)
async def teams_list_members(
    params: Annotated[TeamsListMembersRequest, Query()],
    uow: ListMembersUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TeamsListMembersResponse:
    members = await handler.handle(handler.ListMembers(params.team_id), actor, uow)
    return TeamsListMembersResponse(
        members=[TeamMemberOut.model_validate(m, from_attributes=True) for m in members]
    )
