import uuid
from typing import Protocol

from app.modules.auth.domain.refresh_token import RefreshToken
from app.modules.users.domain.user import User


class UsersPort(Protocol):
    async def get(self, user_id: uuid.UUID) -> User | None: ...


class RefreshTokensPort(Protocol):
    async def get_by_hash_for_update(self, token_hash: str) -> RefreshToken | None: ...

    def add(self, token: RefreshToken) -> None: ...


class RefreshUoW(Protocol):
    @property
    def users(self) -> UsersPort: ...

    @property
    def refresh_tokens(self) -> RefreshTokensPort: ...

    async def commit(self) -> None: ...
