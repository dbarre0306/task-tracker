from collections.abc import AsyncIterator

import pytest

from app.modules.users.persistence.mappers import start_mappers
from app.modules.users.persistence.unit_of_work import UsersSqlUnitOfWork
from app.persistence.session import dispose_engine, get_sessionmaker


@pytest.fixture
async def uow(migrated_db: None) -> AsyncIterator[UsersSqlUnitOfWork]:
    """A real users unit of work against the migrated test database."""
    start_mappers()
    async with get_sessionmaker()() as session:
        yield UsersSqlUnitOfWork(session)
        await session.rollback()
    await dispose_engine()
