import uuid
from typing import Protocol

from app.modules.users.api.types import UserInfo


class UsersApi(Protocol):
    """Calls other modules may make on `users`. Never commits: the request's session does."""

    async def get(self, user_id: uuid.UUID) -> UserInfo | None: ...

    async def get_by_email(self, email: str) -> UserInfo | None: ...

    async def create(self, email: str, full_name: str) -> UserInfo:
        """Add and flush a new user. `email` must already be normalized by the caller."""
        ...
