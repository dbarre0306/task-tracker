"""Sends one claimed delivery: a signed JSON POST to the webhook's URL.

The body is serialized once and those exact bytes are both signed and sent, so a receiver can
verify `X-Signature` by computing the HMAC-SHA256 of the raw body it received with its secret.
Redirects are never followed (a 3xx is a failure), so a public URL can't bounce the worker to an
internal address.
"""

import hashlib
import hmac
import json
import uuid
from dataclasses import dataclass
from datetime import datetime

import httpx

from app.modules.webhooks.domain.claim import Claimed
from app.modules.webhooks.domain.webhook_delivery import MAX_ERROR_LENGTH

TIMEOUT_SECONDS = 10
USER_AGENT = "task-tracker-webhooks/1"


@dataclass(frozen=True)
class SendResult:
    """What happened to one attempt; `lease_until` lets the recorder drop a stale result."""

    delivery_id: uuid.UUID
    lease_until: datetime
    ok: bool
    error: str | None


def build_body(claimed: Claimed) -> bytes:
    """The JSON envelope a receiver gets, as UTF-8 bytes."""
    envelope = {
        "id": str(claimed.id),
        "event": claimed.event,
        "created_at": claimed.created_at.isoformat(),
        "data": claimed.payload,
    }
    return json.dumps(envelope, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sign(secret: str, body: bytes) -> str:
    """The `X-Signature` value: `sha256=` and the hex HMAC-SHA256 of the body."""
    digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def make_client() -> httpx.AsyncClient:
    """The worker's one HTTP client: 10s timeout, no redirects."""
    return httpx.AsyncClient(
        timeout=TIMEOUT_SECONDS,
        follow_redirects=False,
        headers={"User-Agent": USER_AGENT},
    )


def is_redirect(response: httpx.Response) -> bool:
    return 300 <= response.status_code < 400


def describe_failure(response: httpx.Response) -> str:
    if is_redirect(response):
        return f"HTTP {response.status_code} (redirects are not followed)"
    return f"HTTP {response.status_code}"


class Sender:
    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def send(self, claimed: Claimed) -> SendResult:
        body = build_body(claimed)
        headers = {
            "Content-Type": "application/json",
            "X-Event": claimed.event,
            "X-Delivery-Id": str(claimed.id),
            "X-Signature": sign(claimed.secret, body),
        }
        try:
            response = await self._client.post(claimed.url, content=body, headers=headers)
        except httpx.TimeoutException:
            return self._failed(claimed, f"timeout after {TIMEOUT_SECONDS}s")
        except httpx.TransportError as exc:
            return self._failed(claimed, f"connection failed: {exc}")
        if response.is_success:
            return SendResult(claimed.id, claimed.lease_until, ok=True, error=None)
        return self._failed(claimed, describe_failure(response))

    @staticmethod
    def _failed(claimed: Claimed, error: str) -> SendResult:
        return SendResult(claimed.id, claimed.lease_until, ok=False, error=error[:MAX_ERROR_LENGTH])
