import logging
from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm.exc import StaleDataError

from app.config import get_settings
from app.persistence.errors import translate

logger = logging.getLogger(__name__)

_engine: AsyncEngine | None = None
_sessionmaker: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        _engine = create_async_engine(
            get_settings().database_url,
            pool_pre_ping=True,
            # Pin the session time zone so timestamptz values always come back as UTC.
            connect_args={"server_settings": {"timezone": "UTC"}},
        )
    return _engine


def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    global _sessionmaker
    if _sessionmaker is None:
        # TODO: revisit once more slices exist. expire_on_commit=False means
        # reads after the request's commit can be stale (server-generated columns),
        # and with multiple backend instances the pool (default 5+10 per process)
        # must fit within Postgres max_connections.
        _sessionmaker = async_sessionmaker(get_engine(), expire_on_commit=False)
    return _sessionmaker


async def dispose_engine() -> None:
    global _engine, _sessionmaker
    if _engine is not None:
        await _engine.dispose()
    _engine = None
    _sessionmaker = None


async def _rollback(session: AsyncSession) -> None:
    """Roll back, but never let a failing rollback (e.g. a dropped connection) replace the error
    that made us roll back: log it and let the original error propagate."""
    try:
        await session.rollback()
    except Exception:
        logger.exception("session rollback failed")


async def commit_session(session: AsyncSession) -> None:
    """Commit, turning known constraint/version conflicts into domain errors."""
    try:
        await session.commit()
    except (StaleDataError, IntegrityError) as exc:
        await _rollback(session)
        translated = translate(exc)
        if translated is exc:
            raise
        raise translated from exc


async def get_session() -> AsyncGenerator[AsyncSession]:
    """One session (= one transaction) per request, shared by every module's unit of work and api.

    Commits when the endpoint returns normally; rolls back on any exception. Handlers, units of
    work and apis never commit. Always inject it through `SessionDep`: its `scope="function"` runs
    this cleanup before the response is sent, so a failing commit becomes an error response
    instead of a 200 with a lost write.
    """
    async with get_sessionmaker()() as session:
        try:
            yield session
            await commit_session(session)
        except (StaleDataError, IntegrityError) as exc:
            # Conflict raised mid-request (e.g. by a flush); commit_session already translated
            # the ones raised at commit time.
            await _rollback(session)
            translated = translate(exc)
            if translated is exc:
                raise
            raise translated from exc
        except BaseException:
            await _rollback(session)
            raise


# scope="function" runs get_session's commit/rollback as soon as the endpoint returns, before the
# response is sent, so a failing commit becomes an error response. The default scope="request"
# would commit after the 200 has gone out and silently lose the write. The scope is also part of
# FastAPI's dependency cache key, so always inject this alias: a bare Depends(get_session) would
# get a second, separate session.
SessionDep = Annotated[AsyncSession, Depends(get_session, scope="function")]
