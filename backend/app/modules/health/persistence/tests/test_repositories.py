import pytest

from app.modules.health.persistence.repositories import SqlHealthRepository
from app.persistence.session import dispose_engine, get_sessionmaker
from app.persistence.unit_of_work import UnitOfWork


@pytest.mark.db
async def test_ping_succeeds_against_database(migrated_db: None) -> None:
    async with get_sessionmaker()() as session:
        await UnitOfWork(session).repo(SqlHealthRepository).ping()
    await dispose_engine()
