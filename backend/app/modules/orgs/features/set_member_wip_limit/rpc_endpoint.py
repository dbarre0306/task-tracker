from fastapi import APIRouter, Depends

from app.modules.orgs.features.set_member_wip_limit import handler
from app.modules.orgs.features.set_member_wip_limit.schemas import (
    MemberOut,
    OrgsSetMemberWipLimitRequest,
    OrgsSetMemberWipLimitResponse,
)
from app.modules.orgs.features.set_member_wip_limit.unit_of_work import (
    SetMemberWipLimitUnitOfWork,
    get_uow,
)
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "orgs.setMemberWipLimit", response_model=OrgsSetMemberWipLimitResponse)
async def orgs_set_member_wip_limit(
    body: OrgsSetMemberWipLimitRequest,
    uow: SetMemberWipLimitUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> OrgsSetMemberWipLimitResponse:
    cmd = handler.SetMemberWipLimit(body.org_id, body.user_id, body.wip_limit)
    member = await handler.handle(cmd, actor, uow)
    return OrgsSetMemberWipLimitResponse(
        member=MemberOut(
            user_id=member.user_id,
            email=member.email,
            full_name=member.full_name,
            role=member.role,
            wip_limit=member.wip_limit,
        )
    )
