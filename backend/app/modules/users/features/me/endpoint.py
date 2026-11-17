from fastapi import APIRouter, Depends

from app.modules.users.features.me import handler
from app.modules.users.features.me.schemas import UsersMeRequest, UsersMeResponse
from app.modules.users.persistence.unit_of_work import UsersSqlUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_method
from app.shared.http.schemas import UserOut

router = APIRouter()


@rpc_method(router, "users.me", response_model=UsersMeResponse)
async def users_me(
    body: UsersMeRequest,
    actor: Actor = Depends(current_actor),
    uow: UsersSqlUnitOfWork = Depends(get_uow),
) -> UsersMeResponse:
    user = await handler.handle(actor, uow)
    # S1 has no projects yet; S2 fills memberships.
    return UsersMeResponse(
        user=UserOut(id=user.id, email=user.email, full_name=user.full_name), memberships=[]
    )
