from fastapi import APIRouter, Depends

from app.modules.orgs.features.change_member_role import handler
from app.modules.orgs.features.change_member_role.schemas import (
    MemberOut,
    OrgsChangeMemberRoleRequest,
    OrgsChangeMemberRoleResponse,
)
from app.modules.orgs.features.change_member_role.unit_of_work import (
    ChangeMemberRoleUnitOfWork,
    get_uow,
)
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "orgs.changeMemberRole", response_model=OrgsChangeMemberRoleResponse)
async def orgs_change_member_role(
    body: OrgsChangeMemberRoleRequest,
    uow: ChangeMemberRoleUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> OrgsChangeMemberRoleResponse:
    cmd = handler.ChangeMemberRole(body.org_id, body.user_id, body.role)
    member = await handler.handle(cmd, actor, uow)
    return OrgsChangeMemberRoleResponse(
        member=MemberOut(
            user_id=member.user_id,
            email=member.email,
            full_name=member.full_name,
            role=member.role,
            wip_limit=member.wip_limit,
        )
    )
