import uuid
from datetime import datetime
from typing import Protocol

from app.modules.webhooks.domain.claim import DueDelivery
from app.modules.webhooks.domain.webhook import Webhook
from app.modules.webhooks.domain.webhook_delivery import WebhookDelivery


class WebhookRepository(Protocol):
    async def active_for_event(self, team_id: uuid.UUID, event: str) -> list[Webhook]: ...

    async def add(self, hook: Webhook) -> None: ...

    async def get(self, webhook_id: uuid.UUID) -> Webhook | None:
        """The webhook, unless it doesn't exist or is deleted."""
        ...

    async def reset_failures(self, webhook_id: uuid.UUID) -> None:
        """A delivery got through: the run of failed deliveries starts over."""
        ...

    async def count_failure(self, webhook_id: uuid.UUID) -> int:
        """One more delivery failed for good; returns the run of failures so far. Atomic, so
        deliveries failing at once in several workers are each counted."""
        ...

    async def disable(self, webhook_id: uuid.UUID, now: datetime, reason: str) -> bool:
        """Turn off a live, active webhook; False when it already was off or is deleted, so
        only one caller goes on to cancel its pending deliveries."""
        ...


class DeliveryRepository(Protocol):
    async def lock(self, delivery_id: uuid.UUID) -> WebhookDelivery | None:
        """The delivery, locked until the transaction ends, to record an attempt on it."""
        ...

    async def add(self, delivery: WebhookDelivery) -> None:
        """Persist the delivery so rows that refer to it can follow."""
        ...

    async def cancel_pending(self, webhook_id: uuid.UUID, reason: str) -> int:
        """Fail the webhook's deliveries that are still waiting to be sent, with `reason` as
        their error; those being sent, or done, are left alone. Returns how many."""
        ...

    async def lock_due(self, now: datetime, limit: int) -> list[DueDelivery]:
        """Lock up to `limit` deliveries to send, soonest due first: pending ones due by `now`,
        and in-flight ones whose lease ended by `now` (their worker died). Rows another
        transaction has locked are skipped, never waited for, so two workers never get the
        same row."""
        ...

    async def start_attempts(self, ids: list[uuid.UUID], lease_until: datetime) -> None:
        """Mark the deliveries in flight, owned by this worker until `lease_until`."""
        ...

    async def fail_unsent(self, ids: list[uuid.UUID], reason: str) -> None:
        """Give up on the deliveries without sending them, with `reason` as their error."""
        ...
