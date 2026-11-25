import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.persistence.repositories.refresh_tokens import SqlRefreshTokenRepository
from app.persistence.session import commit_session
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.factories import make_refresh_token, make_user

pytestmark = pytest.mark.db


async def _user_id(session: AsyncSession) -> uuid.UUID:
    user = make_user()
    session.add(user)
    await commit_session(session)
    return user.id


async def test_get_by_hash_for_update_returns_token(uow: UnitOfWork, session: AsyncSession) -> None:
    token = make_refresh_token(user_id=await _user_id(session))
    uow.repo(SqlRefreshTokenRepository).add(token)
    await commit_session(session)

    found = await uow.repo(SqlRefreshTokenRepository).get_by_hash_for_update(token.token_hash)
    assert found is not None
    assert found.id == token.id
    assert found.family_id == token.family_id
    assert await uow.repo(SqlRefreshTokenRepository).get_by_hash_for_update("nope") is None


async def test_revoke_family_only_touches_that_family(
    uow: UnitOfWork, session: AsyncSession
) -> None:
    user_id = await _user_id(session)
    family = uuid.uuid4().hex
    other = uuid.uuid4().hex
    a = make_refresh_token(user_id=user_id, family_id=family)
    b = make_refresh_token(user_id=user_id, family_id=family)
    c = make_refresh_token(user_id=user_id, family_id=other)
    for t in (a, b, c):
        uow.repo(SqlRefreshTokenRepository).add(t)
    await commit_session(session)
    hashes = [t.token_hash for t in (a, b, c)]

    await uow.repo(SqlRefreshTokenRepository).revoke_family(family, datetime.now(UTC))
    await commit_session(session)
    session.expire_all()

    for h in hashes[:2]:
        got = await uow.repo(SqlRefreshTokenRepository).get_by_hash_for_update(h)
        assert got is not None
        assert got.revoked_at is not None
    untouched = await uow.repo(SqlRefreshTokenRepository).get_by_hash_for_update(hashes[2])
    assert untouched is not None
    assert untouched.revoked_at is None
