from fastapi import APIRouter, Depends

from app.modules.tasks.features.remove_member import handler
from app.modules.tasks.features.remove_member.schemas import (
    TeamsRemoveMemberRequest,
    TeamsRemoveMemberResponse,
)
from app.modules.tasks.features.remove_member.unit_of_work import (
    RemoveMemberUnitOfWork,
    get_uow,
)
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "teams.removeMember", response_model=TeamsRemoveMemberResponse)
async def teams_remove_member(
    body: TeamsRemoveMemberRequest,
    uow: RemoveMemberUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TeamsRemoveMemberResponse:
    cmd = handler.RemoveMember(body.team_id, body.user_id)
    unassigned = await handler.handle(cmd, actor, uow)
    return TeamsRemoveMemberResponse(unassigned_tasks=unassigned)
