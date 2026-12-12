from collections.abc import AsyncIterator

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker


@pytest.fixture
async def purge_committed_tasks(db_client: AsyncClient) -> AsyncIterator[None]:
    """For tests whose requests commit for real: other DB tests expect these tables empty."""
    yield
    async with get_sessionmaker()() as session:
        for table in (
            "webhook_deliveries",
            "webhooks",
            "tasks",  # cascades to task_tags and comments
            "tags",
            "projects",
            "audit_log",
            "memberships",
            "organizations",
        ):
            await session.execute(text(f"DELETE FROM {table}"))  # noqa: S608
        await commit_session(session)


@pytest.fixture
async def purge_committed_orgs(db_client: AsyncClient) -> AsyncIterator[None]:
    """For tests whose requests commit for real: other DB tests expect these tables empty."""
    yield
    async with get_sessionmaker()() as session:
        for table in ("audit_log", "memberships", "organizations"):
            await session.execute(text(f"DELETE FROM {table}"))  # noqa: S608
        await commit_session(session)


@pytest.fixture
async def purge_committed_projects(db_client: AsyncClient) -> AsyncIterator[None]:
    """For tests whose requests commit for real: other DB tests expect these tables empty."""
    yield
    async with get_sessionmaker()() as session:
        for table in ("projects", "audit_log", "memberships", "organizations"):
            await session.execute(text(f"DELETE FROM {table}"))  # noqa: S608
        await commit_session(session)


@pytest.fixture
async def purge_committed_tags(db_client: AsyncClient) -> AsyncIterator[None]:
    """For tests whose requests commit for real: other DB tests expect these tables empty."""
    yield
    async with get_sessionmaker()() as session:
        for table in ("tags", "audit_log", "memberships", "organizations"):
            await session.execute(text(f"DELETE FROM {table}"))  # noqa: S608
        await commit_session(session)
