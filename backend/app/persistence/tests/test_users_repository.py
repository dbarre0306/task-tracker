import uuid

import pytest

from app.persistence.unit_of_work import SqlUnitOfWork
from app.shared.domain.errors import DomainValidationError
from tests.factories import make_user

pytestmark = pytest.mark.db


async def test_add_then_get_by_email_and_id(uow: SqlUnitOfWork) -> None:
    user = make_user()
    uow.users.add(user)
    await uow.commit()

    found = await uow.users.get_by_email(user.email)
    assert found is not None
    assert found.id == user.id
    assert found.created_at is not None
    assert user.id is not None
    assert await uow.users.get(user.id) is found


async def test_get_missing_returns_none(uow: SqlUnitOfWork) -> None:
    assert await uow.users.get_by_email(f"{uuid.uuid4().hex}@nowhere.test") is None
    assert await uow.users.get(2_000_000_000) is None


async def test_duplicate_email_raises_email_taken(uow: SqlUnitOfWork) -> None:
    first = make_user()
    uow.users.add(first)
    await uow.commit()

    uow.users.add(make_user(email=first.email))
    with pytest.raises(DomainValidationError) as exc:
        await uow.commit()
    assert exc.value.code == "email_taken"
