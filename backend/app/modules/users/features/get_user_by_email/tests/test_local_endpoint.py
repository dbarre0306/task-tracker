import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.features.get_user_by_email.local_endpoint import UserDTO, get_user_by_email
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.db import insert_user

pytestmark = pytest.mark.db


async def test_returns_a_dto(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)

    found = await get_user_by_email(UnitOfWork(db_session), user.email)

    assert found == UserDTO(id=user.id, email=user.email, full_name=user.full_name, is_active=True)


async def test_missing_returns_none(db_session: AsyncSession) -> None:
    uow = UnitOfWork(db_session)
    assert await get_user_by_email(uow, f"{uuid.uuid4().hex}@nowhere.test") is None
