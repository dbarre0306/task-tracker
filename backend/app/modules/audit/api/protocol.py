from typing import Protocol


class AuditApi(Protocol):
    """Calls other modules may make on `audit`. Never commits: the request's session does."""
