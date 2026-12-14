import uuid
from datetime import datetime

AUTO_DISABLE_AFTER = 3
"""Deliveries in a row that must fail (each after all its retries) before a webhook is disabled."""

AUTO_DISABLED_REASON = "3 deliveries in a row failed"


def should_auto_disable(consecutive_failures: int) -> bool:
    """Whether a webhook that has failed this many deliveries in a row must be disabled."""
    return consecutive_failures >= AUTO_DISABLE_AFTER


class Webhook:
    def __init__(
        self,
        team_id: uuid.UUID,
        url: str,
        secret: str,
        events: list[str],
        is_active: bool = True,
        id: uuid.UUID | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
        deleted_at: datetime | None = None,
        disabled_at: datetime | None = None,
        disabled_reason: str | None = None,
        consecutive_failures: int = 0,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.team_id = team_id
        self.url = url
        self.secret = secret
        self.events = events
        self.is_active = is_active
        self.created_at = created_at
        self.updated_at = updated_at
        self.deleted_at = deleted_at
        self.disabled_at = disabled_at
        self.disabled_reason = disabled_reason
        self.consecutive_failures = consecutive_failures

    def soft_delete(self, now: datetime) -> None:
        """Hide the webhook for good; its delivery history stays."""
        self.deleted_at = now

    def enable(self) -> None:
        """Turn the webhook back on with a clean slate: no disabled state, no failures counted."""
        self.is_active = True
        self.disabled_at = None
        self.disabled_reason = None
        self.consecutive_failures = 0
