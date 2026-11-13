from collections.abc import AsyncIterator

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.exc import StaleDataError

from app.persistence.errors import translate
from app.persistence.repositories.refresh_tokens import SqlRefreshTokenRepository
from app.persistence.repositories.users import SqlUserRepository
from app.persistence.session import get_sessionmaker


class SqlUnitOfWork:
    """One session per request. Repositories are attached as attributes story by story."""

    def __init__(self, session: AsyncSession):
        self.session = session
        # TODO: nothing reads _committed (get_uow always rolls back); delete if unused.
        self._committed = False
        self.users = SqlUserRepository(session)
        self.refresh_tokens = SqlRefreshTokenRepository(session)

    async def commit(self) -> None:
        try:
            await self.session.commit()
        except (StaleDataError, IntegrityError) as exc:
            await self.session.rollback()
            translated = translate(exc)
            if translated is exc:
                raise
            raise translated from exc
        self._committed = True

    async def rollback(self) -> None:
        await self.session.rollback()

    async def ping(self) -> None:
        """SELECT 1 — used by the readiness probe."""
        await self.session.execute(text("SELECT 1"))


async def get_uow() -> AsyncIterator[SqlUnitOfWork]:
    """Per-request unit of work: rolled back on exception or when the handler didn't commit."""
    async with get_sessionmaker()() as session:
        uow = SqlUnitOfWork(session)
        try:
            yield uow
        finally:
            # No-op if the handler already committed.
            await session.rollback()
