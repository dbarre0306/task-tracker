import uuid
from typing import Protocol

from app.modules.users.domain.user import User


class UsersPort(Protocol):
    async def get(self, user_id: uuid.UUID) -> User | None: ...


class GetUserUoW(Protocol):
    @property
    def users(self) -> UsersPort: ...
