from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Request, Response

from app.modules.auth.features.logout import handler
from app.modules.auth.features.logout.schemas import AuthLogoutRequest, AuthLogoutResponse
from app.modules.auth.features.logout.unit_of_work import LogoutUnitOfWork, get_uow
from app.shared.http.cookies import REFRESH_COOKIE_NAME, clear_refresh_cookie
from app.shared.http.rpc import rpc_method

router = APIRouter()


@rpc_method(router, "auth.logout", response_model=AuthLogoutResponse)
async def auth_logout(
    request: Request,
    response: Response,
    body: AuthLogoutRequest,
    uow: LogoutUnitOfWork = Depends(get_uow),
) -> AuthLogoutResponse:
    token = request.cookies.get(REFRESH_COOKIE_NAME)
    await handler.handle(handler.Logout(token), uow, datetime.now(UTC))
    clear_refresh_cookie(response)
    return AuthLogoutResponse()
