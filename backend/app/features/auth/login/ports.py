import uuid
from typing import Protocol

from app.shared.domain.entities.password_credential import PasswordCredential
from app.shared.domain.entities.refresh_token import RefreshToken
from app.shared.domain.entities.user import User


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
