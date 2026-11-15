from typing import cast

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.health.persistence.unit_of_work import HealthSqlUnitOfWork
from app.persistence.session import dispose_engine, get_sessionmaker


@pytest.mark.db
async def test_ping_succeeds_against_database(migrated_db: None) -> None:
    async with get_sessionmaker()() as session:
        await HealthSqlUnitOfWork(session).ping()
    await dispose_engine()


def test_health_uow_has_no_repositories() -> None:
    uow = HealthSqlUnitOfWork(cast(AsyncSession, None))
    assert not hasattr(uow, "users")
