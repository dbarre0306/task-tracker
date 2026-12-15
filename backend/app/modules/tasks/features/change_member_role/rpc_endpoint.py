from fastapi import APIRouter, Depends

from app.modules.tasks.features.change_member_role import handler
from app.modules.tasks.features.change_member_role.schemas import (
    MemberOut,
    TeamsChangeMemberRoleRequest,
    TeamsChangeMemberRoleResponse,
)
from app.modules.tasks.features.change_member_role.unit_of_work import (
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
    changed = await handler.handle(cmd, actor, uow)
    m = changed.member
    return TeamsChangeMemberRoleResponse(
        member=MemberOut(
            user_id=m.user_id,
            email=m.email,
            full_name=m.full_name,
            role=m.role,
            wip_limit=m.wip_limit,
        ),
        unassigned_tasks=changed.unassigned_tasks,
    )
