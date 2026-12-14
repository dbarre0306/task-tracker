import uuid
from datetime import datetime
from typing import Protocol

from app.modules.auth.domain.password_credential import PasswordCredential
from app.modules.auth.domain.refresh_token import RefreshToken


class PasswordCredentialRepository(Protocol):
    async def get_by_email(self, email: str) -> PasswordCredential | None: ...

    async def get_by_user_id(self, user_id: uuid.UUID) -> PasswordCredential | None: ...

    def add(self, credential: PasswordCredential) -> None: ...


class RefreshTokenRepository(Protocol):
    def add(self, token: RefreshToken) -> None: ...

    async def get_by_hash_for_update(self, token_hash: str) -> RefreshToken | None: ...

    async def revoke_family(self, family_id: str, now: datetime) -> None: ...
