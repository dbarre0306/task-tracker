import uuid
from typing import Protocol

from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.auth.domain.refresh_token import RefreshToken
from app.modules.users.domain.user import User


class UsersPort(Protocol):
    async def get(self, user_id: uuid.UUID) -> User | None: ...


class PasswordCredentialsPort(Protocol):
    async def get_by_email(self, email: str) -> PasswordCredential | None: ...


class RefreshTokensPort(Protocol):
    def add(self, token: RefreshToken) -> None: ...


class LoginUoW(Protocol):
    @property
    def users(self) -> UsersPort: ...

    @property
    def password_credentials(self) -> PasswordCredentialsPort: ...

    @property
    def refresh_tokens(self) -> RefreshTokensPort: ...

    async def commit(self) -> None: ...
