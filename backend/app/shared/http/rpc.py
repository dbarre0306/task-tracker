"""Slack-style RPC plumbing: `/api/<family>.<method>`, `GET` reads and `POST` (JSON) writes."""

from collections.abc import Callable
from typing import Any, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict

from app.shared.http.errors import ErrorResponse, InvalidArguments, MethodNotAllowed, UnknownMethod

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

    model_config = ConfigDict(extra="forbid", frozen=True)


class OkResponse(BaseModel):
    ok: Literal[True] = True


Verb = Literal["GET", "POST"]

REGISTERED_METHODS: set[str] = set()
METHOD_VERBS: dict[str, Verb] = {}


async def _reject_get_body(request: Request) -> None:
    """Slack rule: never send a request body with GET."""
    if request.headers.get("content-length", "0") != "0" or "transfer-encoding" in request.headers:
        raise InvalidArguments("GET requests must not have a request body.")


def operation_id_for(method: str) -> str:
    """`tasks.setTags` -> `tasksSetTags`."""
    family, _, name = method.partition(".")
    return family + name[:1].upper() + name[1:]


def rpc_get[F: Callable[..., Any]](
    router: APIRouter,
    method: str,
    *,
    response_model: type[BaseModel],
    summary: str | None = None,
) -> Callable[[F], F]:
    """Register the read `GET /api/<method>`: arguments in the query string, never a body.

    The other verb is a 405 from the catch-all router.
    """
    _record(method, "GET")
    return router.get(
        f"/api/{method}",
        response_model=response_model,
        tags=[_family(method)],
        operation_id=operation_id_for(method),
        summary=summary or method,
        responses=_ERROR_DOCS,
        dependencies=[Depends(_reject_get_body)],
    )


def rpc_post[F: Callable[..., Any]](
    router: APIRouter,
    method: str,
    *,
    response_model: type[BaseModel],
    summary: str | None = None,
) -> Callable[[F], F]:
    """Register the write `POST /api/<method>`: all arguments in a JSON body.

    The other verb is a 405 from the catch-all router.
    """
    _record(method, "POST")
    return router.post(
        f"/api/{method}",
        response_model=response_model,
        tags=[_family(method)],
        operation_id=operation_id_for(method),
        summary=summary or method,
        responses=_ERROR_DOCS,
    )


def _family(method: str) -> str:
    return method.split(".", 1)[0]


def _record(method: str, verb: Verb) -> None:
    REGISTERED_METHODS.add(method)
    METHOD_VERBS[method] = verb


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
            raise MethodNotAllowed(METHOD_VERBS[method_name])
        raise UnknownMethod()

    return router
