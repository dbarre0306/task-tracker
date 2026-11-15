from collections.abc import AsyncIterator

import pytest

from app.bootstrap import start_mappers
from app.modules.registration.persistence.unit_of_work import RegistrationSqlUnitOfWork
from app.persistence.session import dispose_engine, get_sessionmaker


@pytest.fixture
async def uow(migrated_db: None) -> AsyncIterator[RegistrationSqlUnitOfWork]:
    """A real registration unit of work against the migrated test database."""
    start_mappers()
    async with get_sessionmaker()() as session:
        yield RegistrationSqlUnitOfWork(session)
        await session.rollback()
    await dispose_engine()
