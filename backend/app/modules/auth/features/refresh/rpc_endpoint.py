from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.modules.auth.features.refresh import handler
from app.modules.auth.features.refresh.schemas import AuthRefreshRequest, AuthRefreshResponse
from app.modules.auth.features.refresh.unit_of_work import RefreshUnitOfWork, get_uow
from app.shared.domain.errors import AuthError
from app.shared.http.cookies import REFRESH_COOKIE_NAME, clear_refresh_cookie, set_refresh_cookie
from app.shared.http.errors import envelope, status_for
from app.shared.http.rpc import rpc_method

router = APIRouter()


@rpc_method(router, "auth.refresh", response_model=AuthRefreshResponse)
async def auth_refresh(
    request: Request,
    response: Response,
    body: AuthRefreshRequest,
    uow: RefreshUnitOfWork = Depends(get_uow),
) -> AuthRefreshResponse | JSONResponse:
    settings = get_settings()
    timings = handler.AuthTimings(
        jwt_secret=settings.jwt_secret,
        access_ttl=timedelta(minutes=settings.jwt_access_ttl_minutes),
        refresh_ttl=timedelta(days=settings.jwt_refresh_ttl_days),
    )
    try:
        result = await handler.handle(
            handler.Refresh(request.cookies.get(REFRESH_COOKIE_NAME)),
            uow,
            datetime.now(UTC),
            timings,
        )
    except AuthError as exc:
        failure = envelope(status_for(exc), exc.code, exc.message, exc.details)
        if not isinstance(exc, handler.TokenAlreadyUsed):
            clear_refresh_cookie(failure)
        return failure
    # Remaining session lifetime is shorter than refresh_ttl after rotation, but the browser
    # cookie max-age is only a hint; the server-side expires_at is authoritative.
    set_refresh_cookie(response, result.refresh_token, timings.refresh_ttl, settings.cookie_secure)
    return AuthRefreshResponse(access_token=result.access_token)
