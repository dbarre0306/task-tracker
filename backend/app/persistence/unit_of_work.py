from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.exc import StaleDataError

from app.persistence.errors import translate


class BaseSqlUnitOfWork:
    """Transaction handling shared by every module's unit of work (one session per request)."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def flush(self) -> None:
        """Emit pending INSERTs now. Mappers have no relationship()s, so the unit of work can't
        order inserts by foreign key; call this between a parent row and the rows pointing at it."""
        await self.session.flush()

    async def commit(self) -> None:
        try:
            await self.session.commit()
        except (StaleDataError, IntegrityError) as exc:
            await self.session.rollback()
            translated = translate(exc)
            if translated is exc:
                raise
            raise translated from exc

    async def rollback(self) -> None:
        await self.session.rollback()
