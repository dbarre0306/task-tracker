from fastapi import APIRouter, Depends

from app.modules.orgs.features.remove_member import handler
from app.modules.orgs.features.remove_member.schemas import (
    OrgsRemoveMemberRequest,
    OrgsRemoveMemberResponse,
)
from app.modules.orgs.features.remove_member.unit_of_work import (
    RemoveMemberUnitOfWork,
    get_uow,
)
from app.shared.actor import Actor
from app.shared.domain.permissions import Action
from app.shared.http.auth import current_actor
from app.shared.http.authorization import authorize
from app.shared.http.rpc import rpc_method

router = APIRouter()


@rpc_method(router, "orgs.removeMember", response_model=OrgsRemoveMemberResponse)
async def orgs_remove_member(
    body: OrgsRemoveMemberRequest,
    uow: RemoveMemberUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> OrgsRemoveMemberResponse:
    await authorize(uow, actor, Action.ORG_MANAGE, org_id=body.org_id)
    await handler.handle(handler.RemoveMember(body.org_id, body.user_id), actor, uow)
    return OrgsRemoveMemberResponse()
