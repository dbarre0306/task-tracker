"""Conventions every RPC method must follow (Slack-style API)."""

import re

import pytest
from httpx import AsyncClient

from app.main import create_app


async def test_success_has_ok_true(client: AsyncClient) -> None:
    r = await client.post("/api/api.test", json={"foo": "bar"})
    assert r.status_code == 200
    assert r.json() == {"ok": True, "args": {"foo": "bar"}}


async def test_empty_object_is_accepted(client: AsyncClient) -> None:
    r = await client.post("/api/api.test", json={})
    assert r.status_code == 200
    assert r.json()["args"] == {}


async def test_unknown_method_is_404(client: AsyncClient) -> None:
    r = await client.post("/api/nope.nothing", json={})
    assert r.status_code == 404
    assert r.json()["ok"] is False
    assert r.json()["error"] == "unknown_method"


async def test_get_on_rpc_url_is_405(client: AsyncClient) -> None:
    r = await client.get("/api/api.test")
    assert r.status_code == 405
    assert r.json()["error"] == "method_not_allowed"


async def test_malformed_json_is_400(client: AsyncClient) -> None:
    r = await client.post(
        "/api/api.test", content=b"{not json", headers={"content-type": "application/json"}
    )
    assert r.status_code == 400
    assert r.json()["error"] == "invalid_json"


async def test_missing_body_is_400(client: AsyncClient) -> None:
    r = await client.post("/api/api.test")
    assert r.status_code == 400
    assert r.json()["error"] == "invalid_json"


async def test_request_id_is_echoed(client: AsyncClient) -> None:
    r = await client.post("/api/api.test", json={}, headers={"X-Request-ID": "abc123"})
    assert r.headers["x-request-id"] == "abc123"
    r2 = await client.post("/api/api.test", json={})
    assert r2.headers["x-request-id"]


@pytest.mark.parametrize("bad", ["has space", "x" * 129, "semi;colon"])
async def test_malformed_request_id_is_replaced(client: AsyncClient, bad: str) -> None:
    r = await client.post("/api/api.test", json={}, headers={"X-Request-ID": bad})
    assert r.headers["x-request-id"] != bad
    assert re.fullmatch(r"[0-9a-f]{32}", r.headers["x-request-id"])


def test_every_api_route_follows_the_rpc_convention() -> None:
    """One verb per method (GET reads, POST writes) under /api/<family>.<method>.

    operationId is lowerCamel without the dot, and GET never declares a request body.
    """
    schema = create_app().openapi()
    rpc_paths = {p: ops for p, ops in schema["paths"].items() if p.startswith("/api/")}
    assert rpc_paths
    for path, ops in rpc_paths.items():
        assert len(ops) == 1 and set(ops) <= {"get", "post"}, path
        ((verb, op),) = ops.items()
        family, dot, method = path.removeprefix("/api/").partition(".")
        assert dot == "." and family and method, path
        assert op["operationId"] == family + method[:1].upper() + method[1:], path
        assert op["tags"] == [family], path
        if verb == "get":
            assert "requestBody" not in op, path
