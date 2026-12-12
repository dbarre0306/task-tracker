import uuid
from typing import Protocol

from app.modules.webhooks.domain.webhook import Webhook
from app.modules.webhooks.domain.webhook_delivery import WebhookDelivery


class WebhookRepository(Protocol):
    async def active_for_event(self, org_id: uuid.UUID, event: str) -> list[Webhook]: ...

    async def add(self, hook: Webhook) -> None: ...

    async def get(self, webhook_id: uuid.UUID) -> Webhook | None:
        """The webhook, unless it doesn't exist or is deleted."""
        ...


class DeliveryRepository(Protocol):
    async def add(self, delivery: WebhookDelivery) -> None:
        """Persist the delivery so rows that refer to it can follow."""
        ...

    async def cancel_pending(self, webhook_id: uuid.UUID, reason: str) -> int:
        """Fail the webhook's deliveries that are still waiting to be sent, with `reason` as
        their error; those being sent, or done, are left alone. Returns how many."""
        ...
