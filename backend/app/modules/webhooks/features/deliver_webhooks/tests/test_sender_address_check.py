import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from ipaddress import IPv4Address, IPv6Address, ip_address

import httpx
import pytest
import respx

from app.modules.webhooks.domain.claim import Claimed
from app.modules.webhooks.domain.url_policy import IPAddress
from app.modules.webhooks.features.deliver_webhooks.sender import (
    Sender,
    make_client,
    system_resolve,
)

NOW = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)
PUBLIC = IPv4Address("93.184.215.14")


def _claimed(url: str = "https://hooks.example.com/hook") -> Claimed:
    return Claimed(
        id=uuid.uuid4(),
        webhook_id=uuid.uuid4(),
        event="task.created",
        payload={"id": "t1"},
        created_at=NOW,
        url=url,
        secret="s3cret",
        lease_until=NOW + timedelta(minutes=2),
    )


class FakeResolver:
    def __init__(self, *addresses: str, error: OSError | None = None) -> None:
        self.addresses: list[IPAddress] = [ip_address(a) for a in addresses]
        self.error = error
        self.calls: list[tuple[str, int]] = []

    async def __call__(self, host: str, port: int) -> list[IPAddress]:
        self.calls.append((host, port))
        if self.error is not None:
            raise self.error
        return self.addresses


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    async with make_client() as client:
        yield client


async def test_connects_to_the_checked_ip_with_host_and_sni(
    client: httpx.AsyncClient, respx_mock: respx.MockRouter
) -> None:
    route = respx_mock.post("https://93.184.215.14/hook").mock(return_value=httpx.Response(200))
    resolve = FakeResolver(str(PUBLIC))

    result = await Sender(client, resolve, allowed_hosts=[]).send(_claimed())

    assert result.ok
    assert resolve.calls == [("hooks.example.com", 443)]
    request = route.calls.last.request
    assert request.headers["Host"] == "hooks.example.com"
    assert request.extensions["sni_hostname"] == "hooks.example.com"


async def test_connects_to_an_ipv6_address_in_brackets(
    client: httpx.AsyncClient, respx_mock: respx.MockRouter
) -> None:
    route = respx_mock.post("https://[2606:2800:21f:cb07:6820:80da:af6b:8b2c]/hook").mock(
        return_value=httpx.Response(200)
    )
    resolve = FakeResolver("2606:2800:21f:cb07:6820:80da:af6b:8b2c")

    result = await Sender(client, resolve, allowed_hosts=[]).send(_claimed())

    assert result.ok
    assert route.calls.last.request.headers["Host"] == "hooks.example.com"


async def test_a_private_resolution_is_blocked_without_a_request(
    client: httpx.AsyncClient, respx_mock: respx.MockRouter
) -> None:
    resolve = FakeResolver("10.0.0.5")

    result = await Sender(client, resolve, allowed_hosts=[]).send(_claimed())

    assert not result.ok
    assert result.error == "blocked: hooks.example.com resolves to a non-public address"
    assert not respx_mock.calls


async def test_any_private_address_among_several_blocks(
    client: httpx.AsyncClient, respx_mock: respx.MockRouter
) -> None:
    resolve = FakeResolver(str(PUBLIC), "10.0.0.1")

    result = await Sender(client, resolve, allowed_hosts=[]).send(_claimed())

    assert result.error == "blocked: hooks.example.com resolves to a non-public address"
    assert not respx_mock.calls


async def test_ipv4_mapped_loopback_is_blocked(
    client: httpx.AsyncClient, respx_mock: respx.MockRouter
) -> None:
    resolve = FakeResolver(str(IPv6Address("::ffff:127.0.0.1")))

    result = await Sender(client, resolve, allowed_hosts=[]).send(_claimed())

    assert result.error == "blocked: hooks.example.com resolves to a non-public address"
    assert not respx_mock.calls


async def test_dns_failure_is_reported(
    client: httpx.AsyncClient, respx_mock: respx.MockRouter
) -> None:
    resolve = FakeResolver(error=OSError("Name or service not known"))

    result = await Sender(client, resolve, allowed_hosts=[]).send(_claimed())

    assert result.error == "DNS lookup failed for hooks.example.com"
    assert not respx_mock.calls


async def test_no_addresses_is_a_dns_failure(
    client: httpx.AsyncClient, respx_mock: respx.MockRouter
) -> None:
    result = await Sender(client, FakeResolver(), allowed_hosts=[]).send(_claimed())

    assert result.error == "DNS lookup failed for hooks.example.com"
    assert not respx_mock.calls


async def test_allowlisted_host_skips_resolution(
    client: httpx.AsyncClient, respx_mock: respx.MockRouter
) -> None:
    route = respx_mock.post("http://webhook-receiver:8080/hook").mock(
        return_value=httpx.Response(200)
    )
    resolve = FakeResolver(error=OSError("must not be called"))
    sender = Sender(client, resolve, allowed_hosts=["webhook-receiver:8080"])

    result = await sender.send(_claimed("http://webhook-receiver:8080/hook"))

    assert result.ok
    assert resolve.calls == []
    assert "sni_hostname" not in route.calls.last.request.extensions


async def test_registration_rules_are_rechecked(
    client: httpx.AsyncClient, respx_mock: respx.MockRouter
) -> None:
    resolve = FakeResolver(str(PUBLIC))

    result = await Sender(client, resolve, allowed_hosts=[]).send(_claimed("http://x.com/hook"))

    assert result.error == "blocked: URL must use https."
    assert resolve.calls == []
    assert not respx_mock.calls


async def test_a_host_dropped_from_the_allowlist_is_blocked_again(
    client: httpx.AsyncClient, respx_mock: respx.MockRouter
) -> None:
    resolve = FakeResolver("172.18.0.5")

    result = await Sender(client, resolve, allowed_hosts=[]).send(
        _claimed("http://webhook-receiver:8080/hook")
    )

    assert result.error == "blocked: URL must use https."
    assert not respx_mock.calls


async def test_system_resolve_returns_each_address_once() -> None:
    assert await system_resolve("127.0.0.1", 443) == [IPv4Address("127.0.0.1")]
