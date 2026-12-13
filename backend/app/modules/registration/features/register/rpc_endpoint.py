from datetime import datetime

from fastapi import APIRouter, Depends, Request

from app.modules.registration.features.register import handler
from app.modules.registration.features.register.schemas import (
    AuthRegisterRequest,
    AuthRegisterResponse,
)
from app.modules.registration.features.register.unit_of_work import RegisterUnitOfWork, get_uow
from app.shared.clock import now
from app.shared.http.rate_limit import limiter
from app.shared.http.rpc import rpc_post
from app.shared.http.schemas import UserOut

router = APIRouter()


@rpc_post(router, "auth.register", response_model=AuthRegisterResponse)
# Each sign-up creates a whole sample workspace, so it is limited like a login.
@limiter.limit("10/minute")
async def auth_register(
    request: Request,
    body: AuthRegisterRequest,
    uow: RegisterUnitOfWork = Depends(get_uow),
    at: datetime = Depends(now),
) -> AuthRegisterResponse:
    cmd = handler.Register(body.full_name, body.workspace_name, body.password)
    user = await handler.handle(cmd, uow, at)
    return AuthRegisterResponse(
        user=UserOut(id=user.id, email=user.email, full_name=user.full_name)
    )
