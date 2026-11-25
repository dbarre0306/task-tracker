import asyncio
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.modules.auth.domain.refresh_token import RefreshToken
from app.modules.auth.features.refresh import handler
from app.modules.auth.features.refresh.handler import AuthTimings, Refresh, RefreshResult
from app.modules.auth.features.refresh.unit_of_work import RefreshUnitOfWork
from app.modules.auth.persistence.repositories.refresh_tokens import SqlRefreshTokenRepository
from app.modules.auth.persistence.tables import refresh_tokens
from app.persistence.session import commit_session, dispose_engine, get_sessionmaker
from app.persistence.unit_of_work import UnitOfWork
from app.shared.domain.errors import AuthError
from app.shared.security import hash_refresh_token, new_refresh_token
from tests.helpers.factories import make_refresh_token, make_user

pytestmark = pytest.mark.db

TIMINGS = AuthTimings(
    "test-secret-that-is-at-least-32-bytes-long", timedelta(minutes=15), timedelta(days=7)
)


async def _refresh(raw: str) -> RefreshResult:
    async with get_sessionmaker()() as session:
        result = await handler.handle(
            Refresh(raw), RefreshUnitOfWork(session), datetime.now(UTC), TIMINGS
        )
        await commit_session(session)  # handlers no longer commit; get_session does in the app
        return result


@pytest.fixture
async def _engine_cleanup() -> AsyncIterator[None]:
    yield
    await dispose_engine()


async def test_concurrent_refresh_with_same_token_has_one_winner(
    migrated_db: None, _engine_cleanup: None
) -> None:
    raw = new_refresh_token()
    family = uuid.uuid4().hex
    async with get_sessionmaker()() as session:
        user = make_user()
        session.add(user)
        await commit_session(session)
        UnitOfWork(session).repo(SqlRefreshTokenRepository).add(
            make_refresh_token(user.id, token_hash=hash_refresh_token(raw), family_id=family)
        )
        await commit_session(session)

    results = await asyncio.gather(_refresh(raw), _refresh(raw), return_exceptions=True)
    wins = [r for r in results if isinstance(r, RefreshResult)]
    losses = [r for r in results if isinstance(r, AuthError)]
    assert len(wins) == 1
    assert len(losses) == 1
    assert losses[0].code == "invalid_auth"

    async with get_sessionmaker()() as session:
        rows = (
            (
                await session.execute(
                    select(RefreshToken).where(refresh_tokens.c.family_id == family)
                )
            )
            .scalars()
            .all()
        )
        assert len(rows) == 2
        by_hash = {r.token_hash: r for r in rows}
        assert by_hash[hash_refresh_token(raw)].used_at is not None
        assert by_hash[hash_refresh_token(wins[0].refresh_token)].used_at is None

    again = await _refresh(wins[0].refresh_token)
    assert again.access_token
