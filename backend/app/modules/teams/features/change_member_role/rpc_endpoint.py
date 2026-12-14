from fastapi import APIRouter, Depends

from app.modules.teams.features.change_member_role import handler
from app.modules.teams.features.change_member_role.schemas import (
    MemberOut,
    TeamsChangeMemberRoleRequest,
    TeamsChangeMemberRoleResponse,
)
from app.modules.teams.features.change_member_role.unit_of_work import (
    ChangeMemberRoleUnitOfWork,
    get_uow,
)
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "teams.changeMemberRole", response_model=TeamsChangeMemberRoleResponse)
async def teams_change_member_role(
    body: TeamsChangeMemberRoleRequest,
    uow: ChangeMemberRoleUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TeamsChangeMemberRoleResponse:
    cmd = handler.ChangeMemberRole(body.team_id, body.user_id, body.role)
    member = await handler.handle(cmd, actor, uow)
    return TeamsChangeMemberRoleResponse(
        member=MemberOut(
            user_id=member.user_id,
            email=member.email,
            full_name=member.full_name,
            role=member.role,
            wip_limit=member.wip_limit,
        )
    )
