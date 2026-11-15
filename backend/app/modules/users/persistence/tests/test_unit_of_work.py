from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.persistence.mappers import start_mappers
from app.modules.users.persistence.unit_of_work import UsersSqlUnitOfWork


def test_start_mappers_is_idempotent() -> None:
    start_mappers()
    start_mappers()


def test_users_uow_exposes_only_users() -> None:
    uow = UsersSqlUnitOfWork(cast(AsyncSession, None))
    assert hasattr(uow, "users")
    assert not hasattr(uow, "refresh_tokens")
    assert not hasattr(uow, "password_credentials")
