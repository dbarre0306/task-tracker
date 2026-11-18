import uuid
from typing import Any, Protocol


class AuditApi(Protocol):
    """Calls other modules may make on `audit`. Never commits: the request's session does."""

    async def record(
        self,
        *,
        org_id: uuid.UUID,
        actor_id: uuid.UUID,
        action: str,
        entity_type: str,
        entity_id: uuid.UUID,
        changes: dict[str, Any],
    ) -> None:
        """Add an audit entry in the caller's transaction (flushed, never committed)."""
        ...
