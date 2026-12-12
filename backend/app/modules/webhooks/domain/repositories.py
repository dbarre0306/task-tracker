import uuid
from typing import Protocol

from app.modules.webhooks.domain.webhook import Webhook
from app.modules.webhooks.domain.webhook_delivery import WebhookDelivery


class WebhookRepository(Protocol):
    async def active_for_event(self, org_id: uuid.UUID, event: str) -> list[Webhook]: ...

    async def add(self, hook: Webhook) -> None: ...


class DeliveryRepository(Protocol):
    async def add(self, delivery: WebhookDelivery) -> None:
        """Persist the delivery so rows that refer to it can follow."""
        ...
