import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any


class DeliveryStatus(StrEnum):
    PENDING = "pending"
    IN_FLIGHT = "in_flight"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class WebhookDelivery:
    def __init__(
        self,
        webhook_id: uuid.UUID,
        event: str,
        payload: dict[str, Any],
        status: DeliveryStatus = DeliveryStatus.PENDING,
        attempts: int = 0,
        next_attempt_at: datetime | None = None,
        last_error: str | None = None,
        id: uuid.UUID | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.webhook_id = webhook_id
        self.event = event
        self.payload = payload
        self.status = status
        self.attempts = attempts
        self.next_attempt_at = next_attempt_at
        self.last_error = last_error
        self.created_at = created_at
        self.updated_at = updated_at
