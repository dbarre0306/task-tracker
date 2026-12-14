"""What the webhook list returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class WebhookListItem:
    """A webhook as the list shows it: never its secret."""

    id: uuid.UUID
    url: str
    events: list[str]
    is_active: bool
    disabled_at: datetime | None
    disabled_reason: str | None
    consecutive_failures: int
    created_at: datetime


class WebhookListQuery(Protocol):
    async def list_for_team(
        self, team_id: uuid.UUID, *, limit: int
    ) -> tuple[list[WebhookListItem], bool]:
        """The team's first `limit` webhooks that aren't deleted, oldest first (the id breaks
        ties), and whether more follow."""
        ...
