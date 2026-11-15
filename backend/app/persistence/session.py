from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings

_engine: AsyncEngine | None = None
_sessionmaker: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        _engine = create_async_engine(get_settings().database_url, pool_pre_ping=True)
    return _engine


def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    global _sessionmaker
    if _sessionmaker is None:
        # TODO: revisit once more slices exist. expire_on_commit=False means
        # post-commit reads can be stale (server-generated columns, any slice
        # that commits twice), and with multiple backend instances the pool
        # (default 5+10 per process) must fit within Postgres max_connections.
        _sessionmaker = async_sessionmaker(get_engine(), expire_on_commit=False)
    return _sessionmaker


async def dispose_engine() -> None:
    global _engine, _sessionmaker
    if _engine is not None:
        await _engine.dispose()
    _engine = None
    _sessionmaker = None


async def get_session() -> AsyncGenerator[AsyncSession]:
    """Per-request session shared by every module's unit of work (FastAPI caches the dependency)."""
    async with get_sessionmaker()() as session:
        try:
            yield session
        finally:
            # No-op if a handler already committed; rolls back anything uncommitted.
            await session.rollback()
