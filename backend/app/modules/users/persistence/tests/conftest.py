from collections.abc import AsyncIterator

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.session import dispose_engine, get_sessionmaker
from app.persistence.unit_of_work import UnitOfWork


@pytest.fixture
async def session(migrated_db: None) -> AsyncIterator[AsyncSession]:
    async with get_sessionmaker()() as session:
        yield session
        await session.rollback()
    await dispose_engine()


@pytest.fixture
def uow(session: AsyncSession) -> UnitOfWork:
    """A real unit of work over `session`, on the migrated test database."""
    return UnitOfWork(session)
