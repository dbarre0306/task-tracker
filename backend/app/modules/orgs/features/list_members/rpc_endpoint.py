from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.modules.orgs.features.list_members import handler
from app.modules.orgs.features.list_members.schemas import (
    MemberOut,
    OrgsListMembersRequest,
    OrgsListMembersResponse,
)
from app.modules.orgs.features.list_members.unit_of_work import ListMembersUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.domain.permissions import Action
from app.shared.http.auth import current_actor
from app.shared.http.authorization import authorize
from app.shared.http.rpc import rpc_method

router = APIRouter()


@rpc_method(router, "orgs.listMembers", response_model=OrgsListMembersResponse, verb="GET")
async def orgs_list_members(
    params: Annotated[OrgsListMembersRequest, Query()],
    uow: ListMembersUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> OrgsListMembersResponse:
    await authorize(uow, actor, Action.ORG_MANAGE, org_id=params.org_id)
    members = await handler.handle(handler.ListMembers(params.org_id), uow)
    return OrgsListMembersResponse(
        members=[
            MemberOut(user_id=m.user_id, email=m.email, full_name=m.full_name, role=m.role)
            for m in members
        ]
    )
