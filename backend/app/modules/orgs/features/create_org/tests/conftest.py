from collections.abc import AsyncIterator

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker


@pytest.fixture(autouse=True)
async def _purge_committed_orgs(db_client: AsyncClient) -> AsyncIterator[None]:
    """These requests commit for real; other DB tests expect empty org-related tables."""
    yield
    async with get_sessionmaker()() as session:
        for table in ("audit_log", "memberships", "organizations"):
            await session.execute(text(f"DELETE FROM {table}"))  # noqa: S608
        await commit_session(session)
