from collections.abc import AsyncIterator

import pytest
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker


@pytest.fixture
async def purge_committed_deliveries(migrated_db: None) -> AsyncIterator[None]:
    """For tests that commit outbox rows so separate transactions can compete for them."""
    yield
    async with get_sessionmaker()() as session:
        for table in ("webhook_deliveries", "webhooks", "organizations"):
            await session.execute(text(f"DELETE FROM {table}"))  # noqa: S608
        await commit_session(session)
