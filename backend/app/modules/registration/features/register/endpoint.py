from fastapi import APIRouter, Depends

from app.modules.registration.features.register import handler
from app.modules.registration.features.register.schemas import (
    AuthRegisterRequest,
    AuthRegisterResponse,
)
from app.modules.registration.persistence.unit_of_work import (
    RegistrationSqlUnitOfWork,
    get_uow,
)
from app.shared.http.rpc import rpc_method
from app.shared.http.schemas import UserOut

router = APIRouter()


@rpc_method(router, "auth.register", response_model=AuthRegisterResponse)
async def auth_register(
    body: AuthRegisterRequest, uow: RegistrationSqlUnitOfWork = Depends(get_uow)
) -> AuthRegisterResponse:
    user = await handler.handle(handler.Register(body.email, body.password, body.full_name), uow)
    # user.id stays loaded after commit because expire_on_commit=False (persistence/session.py).
    return AuthRegisterResponse(
        user=UserOut(id=user.id, email=user.email, full_name=user.full_name)
    )
