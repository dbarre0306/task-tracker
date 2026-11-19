from typing import Protocol

from app.modules.auth.domain.password_credential import PasswordCredential


class PasswordCredentialsPort(Protocol):
    def add(self, credential: PasswordCredential) -> None: ...


class CreatePasswordCredentialUoW(Protocol):
    @property
    def password_credentials(self) -> PasswordCredentialsPort: ...
