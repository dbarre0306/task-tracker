import uuid
from typing import Protocol

from app.modules.users.api import UserInfo


class UsersPort(Protocol):
    async def get_by_email(self, email: str) -> UserInfo | None: ...

    async def create(self, email: str, full_name: str) -> UserInfo: ...


class AuthPort(Protocol):
    async def create_password_credential(
        self, user_id: uuid.UUID, email: str, password: str
    ) -> None: ...


class RegisterUoW(Protocol):
    @property
    def users(self) -> UsersPort: ...

    @property
    def auth(self) -> AuthPort: ...
