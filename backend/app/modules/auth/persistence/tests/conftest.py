from collections.abc import AsyncIterator

import pytest

from app.bootstrap import start_mappers
from app.modules.auth.persistence.unit_of_work import AuthSqlUnitOfWork
from app.persistence.session import dispose_engine, get_sessionmaker
from tests.helpers.db import auth_uow


@pytest.fixture
async def uow(migrated_db: None) -> AsyncIterator[AuthSqlUnitOfWork]:
    """A real auth unit of work against the migrated test database."""
    start_mappers()
    async with get_sessionmaker()() as session:
        yield auth_uow(session)
        await session.rollback()
    await dispose_engine()
