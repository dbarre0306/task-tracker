from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.orgs.list_members import handler
from app.queries.orgs.list_members.schemas import (
    MemberOut,
    OrgsListMembersRequest,
    OrgsListMembersResponse,
)
from app.queries.orgs.list_members.unit_of_work import ListMembersUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "orgs.listMembers", response_model=OrgsListMembersResponse)
async def orgs_list_members(
    params: Annotated[OrgsListMembersRequest, Query()],
    uow: ListMembersUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> OrgsListMembersResponse:
    members = await handler.handle(handler.ListMembers(params.org_id), actor, uow)
    return OrgsListMembersResponse(
        members=[MemberOut.model_validate(m, from_attributes=True) for m in members]
    )
