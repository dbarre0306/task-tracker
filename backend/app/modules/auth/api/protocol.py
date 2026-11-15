import uuid
from typing import Protocol


class AuthApi(Protocol):
    """Calls other modules may make on `auth`. Never commits: the request's session does."""

    async def create_password_credential(
        self, user_id: uuid.UUID, email: str, password: str
    ) -> None:
        """Hash `password` and add a password credential for the user; flushes, no commit."""
        ...
