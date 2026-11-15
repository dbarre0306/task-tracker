from collections.abc import AsyncIterator

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.persistence.mappers import start_mappers
from app.persistence.session import dispose_engine, get_sessionmaker


@pytest.fixture
async def session(migrated_db: None) -> AsyncIterator[AsyncSession]:
    start_mappers()
    async with get_sessionmaker()() as s:
        yield s
        await s.rollback()
    await dispose_engine()
