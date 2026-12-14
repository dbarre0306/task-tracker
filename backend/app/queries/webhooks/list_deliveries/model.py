"""What a webhook's delivery log returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from app.modules.webhooks.domain.webhook_delivery import DeliveryStatus


@dataclass(frozen=True)
class DeliveryItem:
    """One delivery as the log shows it: what was sent and how it went, not its payload."""

    id: uuid.UUID
    event: str
    status: DeliveryStatus
    attempts: int
    next_attempt_at: datetime
    last_error: str | None
    created_at: datetime
    updated_at: datetime


class DeliveriesQuery(Protocol):
    async def webhook_team(self, webhook_id: uuid.UUID) -> uuid.UUID | None:
        """The webhook's team, deleted webhooks included (their history stays readable), or
        None for an unknown id."""
        ...

    async def list_for_webhook(
        self, webhook_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[DeliveryItem], str]:
        """One page of the webhook's deliveries, newest first (the id breaks ties), and an
        opaque cursor for the next page, `""` on the last."""
        ...
