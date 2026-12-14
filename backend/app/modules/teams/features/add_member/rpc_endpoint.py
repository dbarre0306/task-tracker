from fastapi import APIRouter, Depends

from app.modules.teams.features.add_member import handler
from app.modules.teams.features.add_member.schemas import (
    MemberOut,
    TeamsAddMemberRequest,
    TeamsAddMemberResponse,
)
from app.modules.teams.features.add_member.unit_of_work import AddMemberUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "teams.addMember", response_model=TeamsAddMemberResponse)
async def teams_add_member(
    body: TeamsAddMemberRequest,
    uow: AddMemberUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> TeamsAddMemberResponse:
    member = await handler.handle(
        handler.AddMember(body.team_id, body.user_id, body.role), actor, uow
    )
    return TeamsAddMemberResponse(
        member=MemberOut(
            user_id=member.user_id,
            email=member.email,
            full_name=member.full_name,
            role=member.role,
            wip_limit=member.wip_limit,
        )
    )
