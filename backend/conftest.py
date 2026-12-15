import asyncio
import os
import subprocess
import sys
from collections.abc import AsyncIterator, Iterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.config import Settings, get_settings

# Point the whole app at the test database before anything builds an engine.
_TEST_URL = os.environ.get("TEST_DATABASE_URL") or Settings().test_database_url
os.environ["DATABASE_URL"] = _TEST_URL
os.environ["JWT_SECRET"] = "test-secret-that-is-at-least-32-bytes-long"
get_settings.cache_clear()


@pytest.fixture(scope="session", autouse=True)
def _mapped_entities() -> None:
    """Map every module's entities once, so module tests never import `app.bootstrap`."""
    from app.bootstrap import start_mappers

    start_mappers()


@pytest.fixture(scope="session")
def migrated_db() -> Iterator[None]:
    """Create the schema once per session with `alembic upgrade head` (so migrations are tested)."""
    env = {**os.environ, "ALEMBIC_DATABASE_URL": _TEST_URL}
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True, env=env)
    asyncio.run(_insert_test_workspace())
    yield


async def _insert_test_workspace() -> None:
    """Add the "Test" workspace the factories put users and teams in (only the test database)."""
    from tests.helpers.factories import TEST_WORKSPACE_ID

    engine = create_async_engine(_TEST_URL)
    try:
        async with engine.begin() as conn:
            await conn.execute(
                text(
                    "INSERT INTO workspaces (id, name, slug) VALUES (:id, 'Test', 'test')"
                    " ON CONFLICT (id) DO NOTHING"
                ),
                {"id": TEST_WORKSPACE_ID},
            )
    finally:
        await engine.dispose()


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """HTTP client against create_app() (no DB needed until a route touches it)."""
    from app.main import create_app

    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.fixture
async def db_client(migrated_db: None) -> AsyncIterator[AsyncClient]:
    from app.main import create_app
    from app.persistence.session import dispose_engine

    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    await dispose_engine()


@pytest.fixture
async def db_session(migrated_db: None) -> AsyncIterator[AsyncSession]:
    """A session on the migrated test database with every module mapped; rolled back after."""
    from app.persistence.session import dispose_engine, get_sessionmaker

    async with get_sessionmaker()() as session:
        yield session
        await session.rollback()
    await dispose_engine()


@pytest.fixture(autouse=True)
def _reset_rate_limiter() -> None:
    from app.shared.http.rate_limit import limiter

    limiter.reset()
