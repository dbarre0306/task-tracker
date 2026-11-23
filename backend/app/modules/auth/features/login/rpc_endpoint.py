from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Request, Response

from app.config import get_settings
from app.modules.auth.features.login import handler
from app.modules.auth.features.login.schemas import AuthLoginRequest, AuthLoginResponse
from app.modules.auth.persistence.unit_of_work import AuthSqlUnitOfWork, get_uow
from app.shared.http.cookies import set_refresh_cookie
from app.shared.http.rate_limit import limiter
from app.shared.http.rpc import rpc_method
from app.shared.http.schemas import UserOut

router = APIRouter()


@rpc_method(router, "auth.login", response_model=AuthLoginResponse)
@limiter.limit("5/minute")
async def auth_login(
    request: Request,
    response: Response,
    body: AuthLoginRequest,
    uow: AuthSqlUnitOfWork = Depends(get_uow),
) -> AuthLoginResponse:
    settings = get_settings()
    timings = handler.AuthTimings(
        jwt_secret=settings.jwt_secret,
        access_ttl=timedelta(minutes=settings.jwt_access_ttl_minutes),
        refresh_ttl=timedelta(days=settings.jwt_refresh_ttl_days),
    )
    result = await handler.handle(
        handler.Login(body.email, body.password), uow, datetime.now(UTC), timings
    )
    set_refresh_cookie(response, result.refresh_token, timings.refresh_ttl, settings.cookie_secure)
    user = result.user
    return AuthLoginResponse(
        access_token=result.access_token,
        user=UserOut(id=user.id, email=user.email, full_name=user.full_name),
    )
