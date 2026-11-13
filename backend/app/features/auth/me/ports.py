import uuid
from typing import Protocol

from app.shared.domain.entities.user import User


class UsersPort(Protocol):
    async def get(self, user_id: uuid.UUID) -> User | None: ...


class MeUoW(Protocol):
    @property
    def users(self) -> UsersPort: ...
