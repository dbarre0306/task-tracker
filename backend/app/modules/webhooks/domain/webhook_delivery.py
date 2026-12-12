import uuid
from collections.abc import Sequence
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any

MAX_ERROR_LENGTH = 500

# `last_error` of a delivery cancelled before it was sent.
CANCELLED_DELETED = "webhook deleted"
CANCELLED_DISABLED = "webhook disabled"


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

    def record_success(self) -> None:
        """The receiver accepted this attempt."""
        self.attempts += 1
        self.status = DeliveryStatus.SUCCEEDED
        self.last_error = None

    def record_failure(self, now: datetime, error: str, delays: Sequence[timedelta]) -> bool:
        """Count a failed attempt and schedule the next one; True when none is left.

        `delays[n]` is the wait before retry n+1, so a delivery gets `len(delays) + 1` attempts
        and is `failed` once the last of them fails.
        """
        self.attempts += 1
        self.last_error = error[:MAX_ERROR_LENGTH]
        if self.attempts > len(delays):
            self.status = DeliveryStatus.FAILED
            return True
        self.status = DeliveryStatus.PENDING
        self.next_attempt_at = now + delays[self.attempts - 1]
        return False
