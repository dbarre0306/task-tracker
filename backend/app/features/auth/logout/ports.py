from datetime import datetime
from typing import Protocol

from app.shared.domain.entities.refresh_token import RefreshToken


class RefreshTokensPort(Protocol):
    async def get_by_hash_for_update(self, token_hash: str) -> RefreshToken | None: ...

    async def revoke_family(self, family_id: str, now: datetime) -> None: ...


class LogoutUoW(Protocol):
    @property
    def refresh_tokens(self) -> RefreshTokensPort: ...

    async def commit(self) -> None: ...
