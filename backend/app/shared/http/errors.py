"""Domain exception -> HTTP status + Slack-style `{ok: false, error, message, details}` body."""

import logging
from collections.abc import Mapping
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from slowapi.errors import RateLimitExceeded
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.shared.domain.errors import (
    AuthError,
    DomainError,
    DomainValidationError,
    NotFound,
    PermissionDenied,
    VersionConflict,
)

logger = logging.getLogger(__name__)


class ErrorResponse(BaseModel):
    ok: bool = False
    error: str
    message: str
    details: dict[str, Any] | None = None


class UnknownMethod(DomainError):
    code = "unknown_method"
    default_message = "Unknown API method."


class MethodNotAllowed(DomainError):
    code = "method_not_allowed"
    default_message = "Wrong HTTP verb for this method."

    def __init__(self, allow: str = "POST"):
        self.allow = allow
        super().__init__(f"This method only accepts {allow}.")


class InvalidJson(DomainError):
    code = "invalid_json"
    default_message = "Request body is missing or is not valid JSON."


class InvalidArguments(DomainError):
    code = "invalid_arguments"
    default_message = "One or more arguments are invalid."


class RateLimited(DomainError):
    code = "ratelimited"
    default_message = "Too many requests."


_STATUS: dict[type[DomainError], int] = {
    InvalidJson: 400,
    AuthError: 401,
    PermissionDenied: 403,
    NotFound: 404,
    UnknownMethod: 404,
    MethodNotAllowed: 405,
    VersionConflict: 409,
    DomainValidationError: 409,
    InvalidArguments: 422,
    RateLimited: 429,
}


def status_for(exc: DomainError) -> int:
    for cls in type(exc).__mro__:
        if cls in _STATUS:
            return _STATUS[cls]
    return 500


def envelope(
    status: int,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {"ok": False, "error": code, "message": message}
    if details is not None:
        body["details"] = details
    return JSONResponse(body, status_code=status, headers=headers)


async def _domain_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, DomainError)
    headers = {"Allow": exc.allow} if isinstance(exc, MethodNotAllowed) else None
    return envelope(status_for(exc), exc.code, exc.message, exc.details, headers)


async def _validation_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    errors = exc.errors()
    # A body that is absent or not parseable JSON is a 400, not a field-level 422.
    if any(e["type"] in ("json_invalid", "model_attributes_type") for e in errors) or any(
        e["type"] == "missing" and tuple(e["loc"]) == ("body",) for e in errors
    ):
        return envelope(400, InvalidJson.code, InvalidJson.default_message)
    fields = [
        {
            "field": ".".join(str(p) for p in e["loc"][1:])
            if e["loc"][:1] == ("body",)
            else ".".join(str(p) for p in e["loc"]),
            "message": e["msg"],
        }
        for e in errors
    ]
    return envelope(
        422, InvalidArguments.code, InvalidArguments.default_message, {"fields": fields}
    )


async def _http_exception(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    if exc.status_code == 404:
        return envelope(404, UnknownMethod.code, "Not found.")
    if exc.status_code == 405:
        return envelope(
            405, MethodNotAllowed.code, MethodNotAllowed.default_message, None, {"Allow": "POST"}
        )
    return envelope(exc.status_code, "error", str(exc.detail), None, exc.headers)


async def _rate_limited(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RateLimitExceeded)
    return envelope(429, RateLimited.code, RateLimited.default_message, None, {"Retry-After": "60"})


async def _unhandled(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled error", exc_info=exc)
    return envelope(500, "internal_error", "Internal server error.")


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, _domain_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(StarletteHTTPException, _http_exception)
    app.add_exception_handler(RateLimitExceeded, _rate_limited)
    app.add_exception_handler(Exception, _unhandled)
