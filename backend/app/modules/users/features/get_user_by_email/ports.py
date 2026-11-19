from typing import Protocol

from app.modules.users.domain.user import User


class UsersPort(Protocol):
    async def get_by_email(self, email: str) -> User | None: ...


class GetUserByEmailUoW(Protocol):
    @property
    def users(self) -> UsersPort: ...
