import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.features.get_users.local_endpoint import UserDTO, get_users
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.db import insert_user

pytestmark = pytest.mark.db


async def test_returns_dtos_for_the_requested_ids(db_session: AsyncSession) -> None:
    a = await insert_user(db_session)
    b = await insert_user(db_session)
    await insert_user(db_session)  # not requested

    found = await get_users(UnitOfWork(db_session), [a.id, b.id])

    assert {u.id for u in found} == {a.id, b.id}
    assert all(isinstance(u, UserDTO) for u in found)
    by_id = {u.id: u for u in found}
    assert by_id[a.id] == UserDTO(id=a.id, email=a.email, full_name=a.full_name, is_active=True)


async def test_unknown_ids_are_skipped(db_session: AsyncSession) -> None:
    a = await insert_user(db_session)

    found = await get_users(UnitOfWork(db_session), [a.id, uuid.uuid4()])

    assert [u.id for u in found] == [a.id]


async def test_no_ids_gives_no_users(db_session: AsyncSession) -> None:
    assert await get_users(UnitOfWork(db_session), []) == []
