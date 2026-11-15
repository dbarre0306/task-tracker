from typing import Protocol

from app.shared.domain.entities.password_credential import PasswordCredential
from app.shared.domain.entities.user import User


class UsersPort(Protocol):
    async def get_by_email(self, email: str) -> User | None: ...

    def add(self, user: User) -> None: ...


class PasswordCredentialsPort(Protocol):
    def add(self, credential: PasswordCredential) -> None: ...


class RegisterUoW(Protocol):
    @property
    def users(self) -> UsersPort: ...

    @property
    def password_credentials(self) -> PasswordCredentialsPort: ...

    async def flush(self) -> None: ...

    async def commit(self) -> None: ...
