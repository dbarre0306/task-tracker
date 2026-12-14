import uuid
from typing import Protocol

from app.modules.users.domain.user import User


class UserRepository(Protocol):
    async def get(self, user_id: uuid.UUID) -> User | None: ...

    async def get_many(self, user_ids: list[uuid.UUID]) -> list[User]: ...

    async def get_by_email(self, email: str) -> User | None: ...

    def add(self, user: User) -> None: ...

    async def count_in_workspace(self, workspace_id: uuid.UUID) -> int:
        """How many users the workspace has, inactive ones included."""
        ...
