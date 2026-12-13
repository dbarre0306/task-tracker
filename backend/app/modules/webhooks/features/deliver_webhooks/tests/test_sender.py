import hmac
import json
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from ipaddress import IPv4Address
from typing import Any

import httpx
import pytest
import respx

from app.modules.webhooks.domain.claim import Claimed
from app.modules.webhooks.domain.url_policy import IPAddress
from app.modules.webhooks.features.deliver_webhooks.sender import (
    Sender,
    build_body,
    make_client,
    sign,
)

URL = "https://hooks.example.com/in"
PINNED = "https://93.184.215.14/in"
"""Where the request really goes: the URL with its host swapped for the checked address."""
NOW = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)


def _claimed(payload: dict[str, Any] | None = None) -> Claimed:
    return Claimed(
        id=uuid.uuid4(),
        webhook_id=uuid.uuid4(),
        event="task.created",
        payload=payload if payload is not None else {"id": "t1"},
        created_at=NOW,
        url=URL,
        secret="s3cret",
        lease_until=NOW + timedelta(minutes=2),
    )


def _verifies(secret: bytes, request: httpx.Request) -> bool:
    """What a receiver does: HMAC the raw body it got and compare in constant time."""
    expected = "sha256=" + hmac.new(secret, request.content, sha256).hexdigest()
    return hmac.compare_digest(request.headers["X-Signature"], expected)


async def resolve_public(host: str, port: int) -> list[IPAddress]:
    return [IPv4Address("93.184.215.14")]


@pytest.fixture
async def sender() -> AsyncIterator[Sender]:
    async with make_client() as client:
        yield Sender(client, resolve_public, allowed_hosts=[])


async def test_posts_the_signed_body_with_headers(
    sender: Sender, respx_mock: respx.MockRouter
) -> None:
    route = respx_mock.post(PINNED).mock(return_value=httpx.Response(204))
    claimed = _claimed()

    await sender.send(claimed)

    request = route.calls.last.request
    assert request.headers["X-Event"] == "task.created"
    assert request.headers["X-Delivery-Id"] == str(claimed.id)
    assert request.headers["Content-Type"] == "application/json"
    assert request.headers["User-Agent"] == "task-tracker-webhooks/1"
    assert _verifies(b"s3cret", request)
    assert json.loads(request.content) == {
        "id": str(claimed.id),
        "event": "task.created",
        "created_at": NOW.isoformat(),
        "data": {"id": "t1"},
    }


async def test_non_ascii_payload_signature_verifies(
    sender: Sender, respx_mock: respx.MockRouter
) -> None:
    route = respx_mock.post(PINNED).mock(return_value=httpx.Response(200))

    await sender.send(_claimed({"title": "Café ☕"}))

    request = route.calls.last.request
    assert _verifies(b"s3cret", request)
    assert json.loads(request.content)["data"] == {"title": "Café ☕"}


async def test_2xx_is_ok(sender: Sender, respx_mock: respx.MockRouter) -> None:
    respx_mock.post(PINNED).mock(return_value=httpx.Response(202))
    claimed = _claimed()

    result = await sender.send(claimed)

    assert result.ok
    assert result.error is None
    assert result.delivery_id == claimed.id
    assert result.lease_until == claimed.lease_until


async def test_500_is_a_failure_with_http_500(sender: Sender, respx_mock: respx.MockRouter) -> None:
    respx_mock.post(PINNED).mock(return_value=httpx.Response(500))

    result = await sender.send(_claimed())

    assert not result.ok
    assert result.error == "HTTP 500"


async def test_302_is_not_followed(sender: Sender, respx_mock: respx.MockRouter) -> None:
    route = respx_mock.post(PINNED).mock(
        return_value=httpx.Response(302, headers={"Location": "http://169.254.169.254/"})
    )
    metadata = respx_mock.route(host="169.254.169.254")

    result = await sender.send(_claimed())

    assert not result.ok
    assert result.error == "HTTP 302 (redirects are not followed)"
    assert route.call_count == 1
    assert not metadata.called


async def test_timeout_is_reported(sender: Sender, respx_mock: respx.MockRouter) -> None:
    respx_mock.post(PINNED).mock(side_effect=httpx.ReadTimeout("slow"))

    result = await sender.send(_claimed())

    assert not result.ok
    assert result.error == "timeout after 10s"


async def test_connection_error_is_reported(sender: Sender, respx_mock: respx.MockRouter) -> None:
    respx_mock.post(PINNED).mock(side_effect=httpx.ConnectError("refused"))

    result = await sender.send(_claimed())

    assert not result.ok
    assert result.error == "connection failed: refused"


async def test_a_long_error_is_cut_to_500_characters(
    sender: Sender, respx_mock: respx.MockRouter
) -> None:
    respx_mock.post(PINNED).mock(side_effect=httpx.ConnectError("x" * 1000))

    result = await sender.send(_claimed())

    assert result.error is not None
    assert len(result.error) == 500


def test_sign_is_sha256_hmac_hex() -> None:
    body = b'{"a":1}'

    assert sign("k", body) == "sha256=" + hmac.new(b"k", body, sha256).hexdigest()


def test_build_body_is_utf8_json() -> None:
    claimed = _claimed({"title": "Café"})

    body = build_body(claimed)

    assert "Café".encode() in body
    assert json.loads(body.decode("utf-8"))["event"] == "task.created"
