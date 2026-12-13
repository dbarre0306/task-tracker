import asyncio
import logging
import uuid
from collections.abc import AsyncIterator
from datetime import datetime, timedelta
from ipaddress import IPv4Address
from typing import Any

import httpx
import pytest
import respx
from sqlalchemy import text

from app.modules.webhooks.domain.url_policy import IPAddress
from app.modules.webhooks.domain.webhook_delivery import WebhookDelivery
from app.modules.webhooks.features.deliver_webhooks import worker
from app.modules.webhooks.features.deliver_webhooks.sender import Sender, make_client
from app.persistence.session import commit_session, get_sessionmaker
from app.shared.clock import now
from tests.helpers.db import insert_organization, insert_webhook

PINNED = "https://93.184.215.14/hook"
"""Where the helper's webhook URL, https://example.test/hook, goes once resolved and pinned."""
DELAYS = [timedelta(seconds=5), timedelta(seconds=5)]


async def resolve_public(host: str, port: int) -> list[IPAddress]:
    return [IPv4Address("93.184.215.14")]


@pytest.fixture
async def sender() -> AsyncIterator[Sender]:
    async with make_client() as client:
        yield Sender(client, resolve_public, allowed_hosts=[])


async def _enqueue() -> uuid.UUID:
    """Commit a webhook and one delivery for it, due now (as the outbox writes them)."""
    async with get_sessionmaker()() as session:
        org = await insert_organization(session)
        webhook = await insert_webhook(session, org.id, ["task.created"])
        delivery = WebhookDelivery(webhook.id, "task.created", {"id": "t1"})
        session.add(delivery)
        await commit_session(session)
        return delivery.id


async def _delivery(delivery_id: uuid.UUID) -> Any:
    async with get_sessionmaker()() as s:
        return (
            await s.execute(
                text(
                    "SELECT status, attempts, next_attempt_at, last_error"
                    " FROM webhook_deliveries WHERE id = :i"
                ),
                {"i": delivery_id},
            )
        ).one()


@pytest.mark.db
@pytest.mark.usefixtures("purge_committed_deliveries")
async def test_a_due_delivery_is_sent_and_marked_succeeded(
    sender: Sender, respx_mock: respx.MockRouter
) -> None:
    route = respx_mock.post(PINNED).mock(return_value=httpx.Response(200))
    delivery_id = await _enqueue()

    claimed = await worker.run_once(sender, DELAYS)

    assert claimed == 1
    assert route.call_count == 1
    assert route.calls.last.request.headers["X-Delivery-Id"] == str(delivery_id)
    row = await _delivery(delivery_id)
    assert (row.status, row.attempts, row.last_error) == ("succeeded", 1, None)


@pytest.mark.db
@pytest.mark.usefixtures("purge_committed_deliveries")
async def test_a_failing_endpoint_retries_then_fails(
    sender: Sender, respx_mock: respx.MockRouter
) -> None:
    route = respx_mock.post(PINNED).mock(return_value=httpx.Response(500))
    delivery_id = await _enqueue()
    clock = _Clock(now() + timedelta(seconds=1))

    for _ in range(3):
        assert await worker.run_once(sender, DELAYS, clock=clock) == 1
        row = await _delivery(delivery_id)
        clock.at = row.next_attempt_at + timedelta(seconds=1)  # step past the next retry

    assert route.call_count == 3
    row = await _delivery(delivery_id)
    assert (row.status, row.attempts, row.last_error) == ("failed", 3, "HTTP 500")
    assert await worker.run_once(sender, DELAYS, clock=clock) == 0


@pytest.mark.db
@pytest.mark.usefixtures("purge_committed_deliveries")
async def test_nothing_due_claims_nothing(sender: Sender, respx_mock: respx.MockRouter) -> None:
    assert await worker.run_once(sender, DELAYS) == 0
    assert not respx_mock.calls


class _Clock:
    def __init__(self, at: datetime) -> None:
        self.at = at

    def __call__(self) -> datetime:
        return self.at


async def test_run_forever_survives_an_error_and_stops_on_the_event(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    stop = asyncio.Event()
    calls = 0

    async def flaky_run_once(*args: object, **kwargs: object) -> int:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("database went away")
        stop.set()
        return 0

    monkeypatch.setattr(worker, "run_once", flaky_run_once)

    with caplog.at_level(logging.ERROR):
        await asyncio.wait_for(
            worker.run_forever(object(), DELAYS, stop, idle_sleep=0.01),  # type: ignore[arg-type]
            timeout=2,
        )

    assert calls == 2
    assert "database went away" in caplog.text


async def test_a_full_batch_runs_again_without_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    stop = asyncio.Event()
    batches = [10, 10, 0]

    async def run_once(*args: object, batch_size: int = 10, **kwargs: object) -> int:
        claimed = batches.pop(0)
        if not batches:
            stop.set()
        return claimed

    monkeypatch.setattr(worker, "run_once", run_once)

    # An idle sleep this long would time the test out if a full batch waited for it.
    await asyncio.wait_for(
        worker.run_forever(object(), DELAYS, stop, idle_sleep=60),  # type: ignore[arg-type]
        timeout=2,
    )

    assert batches == []
