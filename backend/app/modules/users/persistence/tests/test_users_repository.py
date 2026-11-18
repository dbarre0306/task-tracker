import uuid

import pytest

from app.modules.users.persistence.unit_of_work import UsersSqlUnitOfWork
from app.persistence.session import commit_session
from app.shared.domain.errors import DomainValidationError
from tests.helpers.factories import make_user

pytestmark = pytest.mark.db


async def test_add_then_get_by_email_and_id(uow: UsersSqlUnitOfWork) -> None:
    user = make_user()
    uow.users.add(user)
    await commit_session(uow.session)

    found = await uow.users.get_by_email(user.email)
    assert found is not None
    assert found.id == user.id
    assert found.created_at is not None
    assert await uow.users.get(user.id) is found


async def test_get_missing_returns_none(uow: UsersSqlUnitOfWork) -> None:
    assert await uow.users.get_by_email(f"{uuid.uuid4().hex}@nowhere.test") is None
    assert await uow.users.get(uuid.uuid4()) is None


async def test_duplicate_email_raises_email_taken(uow: UsersSqlUnitOfWork) -> None:
    first = make_user()
    uow.users.add(first)
    await commit_session(uow.session)

    uow.users.add(make_user(email=first.email))
    with pytest.raises(DomainValidationError) as exc:
        await commit_session(uow.session)
    assert exc.value.code == "email_taken"
