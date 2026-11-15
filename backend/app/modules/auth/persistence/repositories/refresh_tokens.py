from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.domain.refresh_token import RefreshToken
from app.modules.auth.persistence.tables import refresh_tokens


class SqlRefreshTokenRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def add(self, token: RefreshToken) -> None:
        self._session.add(token)

    async def get_by_hash_for_update(self, token_hash: str) -> RefreshToken | None:
        """Fetch a token by hash, taking an exclusive row lock until commit/rollback."""
        result = await self._session.execute(
            select(RefreshToken)
            .where(refresh_tokens.c.token_hash == token_hash)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return result.scalar_one_or_none()

    async def revoke_family(self, family_id: str, now: datetime) -> None:
        """Mark every unrevoked token in the family as revoked at `now`."""
        await self._session.execute(
            update(RefreshToken)
            .where(refresh_tokens.c.family_id == family_id, refresh_tokens.c.revoked_at.is_(None))
            .values(revoked_at=now)
            .execution_options(synchronize_session="fetch")
        )
