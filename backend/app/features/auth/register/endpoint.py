from fastapi import APIRouter, Depends

from app.features.auth.register import handler
from app.features.auth.register.schemas import AuthRegisterRequest, AuthRegisterResponse
from app.persistence.unit_of_work import SqlUnitOfWork, get_uow
from app.shared.http.rpc import rpc_method
from app.shared.http.schemas import UserOut

router = APIRouter()


@rpc_method(router, "auth.register", response_model=AuthRegisterResponse)
async def auth_register(
    body: AuthRegisterRequest, uow: SqlUnitOfWork = Depends(get_uow)
) -> AuthRegisterResponse:
    user = await handler.handle(handler.Register(body.email, body.password, body.full_name), uow)
    # user.id stays loaded after commit because expire_on_commit=False (persistence/session.py).
    assert user.id is not None
    return AuthRegisterResponse(
        user=UserOut(id=user.id, email=user.email, full_name=user.full_name)
    )
