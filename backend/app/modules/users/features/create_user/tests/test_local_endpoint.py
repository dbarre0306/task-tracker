import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.domain.user import User
from app.modules.users.features.create_user.local_endpoint import create_user
from app.persistence.session import commit_session, get_sessionmaker
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.factories import TEST_WORKSPACE_ID

pytestmark = pytest.mark.db


async def test_returns_dto_and_flushes_without_committing(db_session: AsyncSession) -> None:
    email = f"{uuid.uuid4().hex}@example.test"

    dto = await create_user(UnitOfWork(db_session), email, "New Person", TEST_WORKSPACE_ID)

    assert (dto.email, dto.full_name, dto.is_active) == (email, "New Person", True)
    assert dto.workspace_id == TEST_WORKSPACE_ID
    assert await db_session.get(User, dto.id) is not None  # flushed: visible in this session
    async with get_sessionmaker()() as other:
        assert await other.get(User, dto.id) is None  # not committed
    await commit_session(db_session)
    async with get_sessionmaker()() as other:
        assert await other.get(User, dto.id) is not None
