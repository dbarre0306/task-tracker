from collections.abc import AsyncIterator

import pytest

from app.persistence.mappers import start_mappers
from app.persistence.session import dispose_engine, get_sessionmaker
from app.persistence.unit_of_work import SqlUnitOfWork


@pytest.fixture
async def uow(migrated_db: None) -> AsyncIterator[SqlUnitOfWork]:
    """A real unit of work against the migrated test database."""
    start_mappers()
    async with get_sessionmaker()() as session:
        yield SqlUnitOfWork(session)
        await session.rollback()
    await dispose_engine()
