import dataclasses
import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.api.dependencies import SqlUsersApi
from app.modules.users.api.types import UserInfo
from app.modules.users.domain.user import User
from app.persistence.session import commit_session, get_sessionmaker
from tests.helpers.db import insert_user

pytestmark = pytest.mark.db


async def test_get_and_get_by_email_return_user_info(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    api = SqlUsersApi(db_session)

    by_id = await api.get(user.id)
    by_email = await api.get_by_email(user.email)

    assert by_id == UserInfo(user.id, user.email, user.full_name, True)
    assert by_email == by_id
    assert not isinstance(by_id, User)


async def test_get_missing_returns_none(db_session: AsyncSession) -> None:
    api = SqlUsersApi(db_session)
    assert await api.get(uuid.uuid4()) is None
    assert await api.get_by_email(f"{uuid.uuid4().hex}@nowhere.test") is None


async def test_create_returns_info_and_flushes_without_committing(db_session: AsyncSession) -> None:
    email = f"{uuid.uuid4().hex}@example.test"
    info = await SqlUsersApi(db_session).create(email, "New Person")

    assert info.email == email
    assert info.full_name == "New Person"
    assert info.is_active is True
    assert await db_session.get(User, info.id) is not None  # flushed: visible in this session
    async with get_sessionmaker()() as other:
        assert await other.get(User, info.id) is None  # not committed
    await commit_session(db_session)
    async with get_sessionmaker()() as other:
        assert await other.get(User, info.id) is not None


def test_user_info_is_frozen() -> None:
    info = UserInfo(uuid.uuid4(), "a@x.com", "A", True)
    with pytest.raises(dataclasses.FrozenInstanceError):
        info.email = "b@x.com"  # type: ignore[misc]
