import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class UserInfo:
    """What other modules may know about a user."""

    id: uuid.UUID
    email: str
    full_name: str
    is_active: bool
