"""Strict verb enforcement: GET reads (no body), POST writes, the other verb is a 405."""

from collections.abc import AsyncIterator

import pytest
from fastapi import APIRouter, FastAPI
from httpx import ASGITransport, AsyncClient

from app.shared.http import rpc
from app.shared.http.errors import register_error_handlers
from app.shared.http.rpc import OkResponse, build_catch_all_router, rpc_method


@pytest.fixture
async def verbs_client(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[AsyncClient]:
    # Isolate the global registries so the test methods don't leak into other tests.
    monkeypatch.setattr(rpc, "REGISTERED_METHODS", set(rpc.REGISTERED_METHODS))
    monkeypatch.setattr(rpc, "METHOD_VERBS", dict(rpc.METHOD_VERBS))
    router = APIRouter()

    @rpc_method(router, "verbs.read", response_model=OkResponse, verb="GET")
    async def read() -> OkResponse:
        return OkResponse()

    @rpc_method(router, "verbs.write", response_model=OkResponse)
    async def write() -> OkResponse:
        return OkResponse()

    app = FastAPI()
    register_error_handlers(app)
    app.include_router(router)
    app.include_router(build_catch_all_router())
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def test_get_method_accepts_get(verbs_client: AsyncClient) -> None:
    r = await verbs_client.get("/api/verbs.read")
    assert r.status_code == 200
    assert r.json() == {"ok": True}


async def test_post_method_accepts_post(verbs_client: AsyncClient) -> None:
    r = await verbs_client.post("/api/verbs.write")
    assert r.status_code == 200


async def test_post_to_get_method_is_405_with_allow_get(verbs_client: AsyncClient) -> None:
    r = await verbs_client.post("/api/verbs.read", json={})
    assert r.status_code == 405
    assert r.headers["allow"] == "GET"
    assert r.json()["error"] == "method_not_allowed"


async def test_get_to_post_method_is_405_with_allow_post(verbs_client: AsyncClient) -> None:
    r = await verbs_client.get("/api/verbs.write")
    assert r.status_code == 405
    assert r.headers["allow"] == "POST"
    assert r.json()["error"] == "method_not_allowed"


@pytest.mark.parametrize("verb", ["PUT", "PATCH", "DELETE"])
async def test_other_verbs_are_405(verbs_client: AsyncClient, verb: str) -> None:
    r = await verbs_client.request(verb, "/api/verbs.read")
    assert r.status_code == 405
    assert r.headers["allow"] == "GET"


async def test_get_with_body_is_rejected(verbs_client: AsyncClient) -> None:
    r = await verbs_client.request("GET", "/api/verbs.read", json={})
    assert r.status_code == 422
    assert r.json()["error"] == "invalid_arguments"
    assert "body" in r.json()["message"]


async def test_get_with_empty_content_is_accepted(verbs_client: AsyncClient) -> None:
    r = await verbs_client.request("GET", "/api/verbs.read", content=b"")
    assert r.status_code == 200


async def test_unknown_method_is_still_404(verbs_client: AsyncClient) -> None:
    r = await verbs_client.get("/api/verbs.nope")
    assert r.status_code == 404
    assert r.json()["error"] == "unknown_method"
