from typing import Protocol

from app.shared.domain.entities.user import User


class UsersPort(Protocol):
    async def get_by_email(self, email: str) -> User | None: ...

    def add(self, user: User) -> None: ...


class RegisterUoW(Protocol):
    @property
    def users(self) -> UsersPort: ...

    async def commit(self) -> None: ...
