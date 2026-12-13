"""Sends one claimed delivery: a signed JSON POST to the webhook's URL.

The body is serialized once and those exact bytes are both signed and sent, so a receiver can
verify `X-Signature` by computing the HMAC-SHA256 of the raw body it received with its secret.
Redirects are never followed (a 3xx is a failure), so a public URL can't bounce the worker to an
internal address.

Before each send the URL is checked again (the rules or the allowlist may have changed since
registration), then its host is resolved and every address must be public. The request goes to
the first of those addresses, with the original host in `Host` and in TLS SNI, so the address
that was checked is the one connected to (a second lookup could answer differently). An
allowlisted `host:port` is sent to as is, unresolved.
"""

import asyncio
import hashlib
import hmac
import json
import socket
import uuid
from collections.abc import Awaitable, Callable, Collection
from dataclasses import dataclass
from datetime import datetime
from ipaddress import ip_address

import httpx

from app.modules.webhooks.domain.claim import Claimed
from app.modules.webhooks.domain.url_policy import (
    IPAddress,
    check_url,
    is_allowlisted,
    is_public_address,
)
from app.modules.webhooks.domain.webhook_delivery import MAX_ERROR_LENGTH

TIMEOUT_SECONDS = 10
USER_AGENT = "task-tracker-webhooks/1"

type Resolver = Callable[[str, int], Awaitable[list[IPAddress]]]
"""Looks a host up: the addresses `host` has for connecting to `port`."""


async def system_resolve(host: str, port: int) -> list[IPAddress]:
    """The host's addresses from the system resolver, without repeats, in its order."""
    infos = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return list(dict.fromkeys(ip_address(info[4][0]) for info in infos))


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


def are_all_public(addresses: list[IPAddress]) -> bool:
    return all(is_public_address(ip) for ip in addresses)


def host_header(host: str) -> str:
    """`Host` for a pinned request; always port 443 there, so the host alone (IPv6 bracketed)."""
    return f"[{host}]" if ":" in host else host


class Sender:
    def __init__(
        self, client: httpx.AsyncClient, resolve: Resolver, allowed_hosts: Collection[str]
    ) -> None:
        self._client = client
        self._resolve = resolve
        self._allowed_hosts = allowed_hosts

    async def send(self, claimed: Claimed) -> SendResult:
        reason = check_url(claimed.url, self._allowed_hosts)
        if reason is not None:
            return self._failed(claimed, f"blocked: {reason}")
        url = httpx.URL(claimed.url)
        if is_allowlisted(claimed.url, self._allowed_hosts):
            return await self._post(claimed, url, headers={}, extensions={})
        host = url.host.rstrip(".")
        try:
            addresses = await self._resolve(host, url.port or 443)
        except OSError:
            addresses = []
        if not addresses:
            return self._failed(claimed, f"DNS lookup failed for {host}")
        if not are_all_public(addresses):
            return self._failed(claimed, f"blocked: {host} resolves to a non-public address")
        pinned = url.copy_with(host=str(addresses[0]))
        return await self._post(
            claimed,
            pinned,
            headers={"Host": host_header(host)},
            extensions={"sni_hostname": host},
        )

    async def _post(
        self,
        claimed: Claimed,
        url: httpx.URL,
        headers: dict[str, str],
        extensions: dict[str, str],
    ) -> SendResult:
        body = build_body(claimed)
        all_headers = {
            **headers,
            "Content-Type": "application/json",
            "X-Event": claimed.event,
            "X-Delivery-Id": str(claimed.id),
            "X-Signature": sign(claimed.secret, body),
        }
        try:
            response = await self._client.post(
                url, content=body, headers=all_headers, extensions=extensions
            )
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
