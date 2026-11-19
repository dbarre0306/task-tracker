from typing import Protocol

from app.modules.users.domain.user import User


class UsersPort(Protocol):
    def add(self, user: User) -> None: ...


class CreateUserUoW(Protocol):
    @property
    def users(self) -> UsersPort: ...
