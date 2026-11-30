from fastapi import APIRouter, Depends

from app.modules.orgs.features.add_member import handler
from app.modules.orgs.features.add_member.schemas import (
    MemberOut,
    OrgsAddMemberRequest,
    OrgsAddMemberResponse,
)
from app.modules.orgs.features.add_member.unit_of_work import AddMemberUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.domain.permissions import Action
from app.shared.http.auth import current_actor
from app.shared.http.authorization import authorize
from app.shared.http.rpc import rpc_method

router = APIRouter()


@rpc_method(router, "orgs.addMember", response_model=OrgsAddMemberResponse)
async def orgs_add_member(
    body: OrgsAddMemberRequest,
    uow: AddMemberUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> OrgsAddMemberResponse:
    await authorize(uow, actor, Action.ORG_MANAGE, org_id=body.org_id)
    member = await handler.handle(handler.AddMember(body.org_id, body.email, body.role), actor, uow)
    return OrgsAddMemberResponse(
        member=MemberOut(
            user_id=member.user_id,
            email=member.email,
            full_name=member.full_name,
            role=member.role,
        )
    )
