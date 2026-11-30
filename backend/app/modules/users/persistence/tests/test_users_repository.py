import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.persistence.repository import SqlUserRepository
from app.persistence.session import commit_session
from app.persistence.unit_of_work import UnitOfWork
from app.shared.domain.errors import DomainValidationError
from tests.helpers.factories import make_user

pytestmark = pytest.mark.db


async def test_add_then_get_by_email_and_id(uow: UnitOfWork, session: AsyncSession) -> None:
    user = make_user()
    uow.repo(SqlUserRepository).add(user)
    await commit_session(session)

    found = await uow.repo(SqlUserRepository).get_by_email(user.email)
    assert found is not None
    assert found.id == user.id
    assert found.created_at is not None
    assert await uow.repo(SqlUserRepository).get(user.id) is found


async def test_get_missing_returns_none(uow: UnitOfWork, session: AsyncSession) -> None:
    assert (
        await uow.repo(SqlUserRepository).get_by_email(f"{uuid.uuid4().hex}@nowhere.test") is None
    )
    assert await uow.repo(SqlUserRepository).get(uuid.uuid4()) is None


async def test_duplicate_email_raises_email_taken(uow: UnitOfWork, session: AsyncSession) -> None:
    first = make_user()
    uow.repo(SqlUserRepository).add(first)
    await commit_session(session)

    uow.repo(SqlUserRepository).add(make_user(email=first.email))
    with pytest.raises(DomainValidationError) as exc:
        await commit_session(session)
    assert exc.value.code == "email_taken"


async def test_get_many_returns_only_the_requested_users(
    uow: UnitOfWork, session: AsyncSession
) -> None:
    wanted, other = make_user(), make_user()
    repo = uow.repo(SqlUserRepository)
    repo.add(wanted)
    repo.add(other)
    await commit_session(session)

    found = await repo.get_many([wanted.id, uuid.uuid4()])

    assert [u.id for u in found] == [wanted.id]
