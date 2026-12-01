from fastapi import APIRouter, Depends

from app.modules.users.features.me import handler
from app.modules.users.features.me.schemas import UsersMeResponse
from app.modules.users.features.me.unit_of_work import MeUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get
from app.shared.http.schemas import UserOut

router = APIRouter()


@rpc_get(router, "users.me", response_model=UsersMeResponse)
async def users_me(
    uow: MeUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> UsersMeResponse:
    user = await handler.handle(actor, uow)
    return UsersMeResponse(user=UserOut(id=user.id, email=user.email, full_name=user.full_name))
