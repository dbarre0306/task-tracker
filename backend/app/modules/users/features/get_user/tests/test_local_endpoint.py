import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.domain.user import User
from app.modules.users.features.get_user.local_endpoint import UserDTO, get_user
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.db import insert_user

pytestmark = pytest.mark.db


async def test_returns_a_dto_not_the_entity(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)

    found = await get_user(UnitOfWork(db_session), user.id)

    assert found == UserDTO(id=user.id, email=user.email, full_name=user.full_name, is_active=True)
    assert not isinstance(found, User)


async def test_missing_returns_none(db_session: AsyncSession) -> None:
    assert await get_user(UnitOfWork(db_session), uuid.uuid4()) is None


def test_dto_is_frozen() -> None:
    dto = UserDTO(id=uuid.uuid4(), email="a@x.com", full_name="A", is_active=True)
    with pytest.raises(ValueError, match="frozen"):
        dto.email = "b@x.com"  # type: ignore[misc]
