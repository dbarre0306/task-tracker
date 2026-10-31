"""Slack-style RPC plumbing: every method is `POST /api/<family>.<method>` with a JSON body."""

from collections.abc import Callable
from typing import Any, Literal, TypeVar

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict

from app.shared.http.errors import ErrorResponse, MethodNotAllowed, UnknownMethod

F = TypeVar("F", bound=Callable[..., Any])

_ERROR_DOCS: dict[int | str, dict[str, Any]] = {
    code: {"model": ErrorResponse, "description": desc}
    for code, desc in {
        400: "invalid_json",
        401: "not_authed / invalid_auth / token_expired",
        403: "permission_denied",
        404: "not_found / unknown_method",
        409: "conflict (e.g. task_version_conflict)",
        422: "invalid_arguments",
        429: "ratelimited",
    }.items()
}


class RpcRequest(BaseModel):
    """Base for every method's request model: unknown arguments are an error."""

    model_config = ConfigDict(extra="forbid")


class OkResponse(BaseModel):
    ok: Literal[True] = True


REGISTERED_METHODS: set[str] = set()


def operation_id_for(method: str) -> str:
    """`tasks.setTags` -> `tasksSetTags`."""
    family, _, name = method.partition(".")
    return family + name[:1].upper() + name[1:]


def rpc_method(
    router: APIRouter, method: str, *, response_model: type[BaseModel], summary: str | None = None
) -> Callable[[F], F]:
    """Register `POST /api/<method>` with the OpenAPI tag, operation id and error docs."""
    family = method.split(".", 1)[0]
    REGISTERED_METHODS.add(method)
    return router.post(
        f"/api/{method}",
        response_model=response_model,
        tags=[family],
        operation_id=operation_id_for(method),
        summary=summary or method,
        responses=_ERROR_DOCS,
    )


def build_catch_all_router() -> APIRouter:
    """Last-registered route: unknown RPC method -> 404, wrong verb on a known one -> 405."""
    router = APIRouter()

    @router.api_route(
        "/api/{method_name:path}",
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"],
        include_in_schema=False,
    )
    async def unknown_or_wrong_verb(_: Request, method_name: str) -> None:
        if method_name in REGISTERED_METHODS:
            raise MethodNotAllowed()
        raise UnknownMethod()

    return router
