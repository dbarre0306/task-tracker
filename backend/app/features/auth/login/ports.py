from typing import Protocol

from app.shared.domain.entities.refresh_token import RefreshToken
from app.shared.domain.entities.user import User


class UsersPort(Protocol):
    async def get_by_email(self, email: str) -> User | None: ...


class RefreshTokensPort(Protocol):
    def add(self, token: RefreshToken) -> None: ...


class LoginUoW(Protocol):
    @property
    def users(self) -> UsersPort: ...

    @property
    def refresh_tokens(self) -> RefreshTokensPort: ...

    async def commit(self) -> None: ...
