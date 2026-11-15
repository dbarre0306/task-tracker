import uuid

import pytest

from app.modules.auth.persistence.unit_of_work import AuthSqlUnitOfWork
from app.shared.domain.errors import DomainValidationError
from tests.factories import make_password_credential, make_user

pytestmark = pytest.mark.db


async def test_add_then_get_by_email(uow: AuthSqlUnitOfWork) -> None:
    user = make_user()
    uow.users.add(user)
    await uow.flush()
    credential = make_password_credential(user)
    uow.password_credentials.add(credential)
    await uow.commit()

    found = await uow.password_credentials.get_by_email(credential.email)
    assert found is not None
    assert found.user_id == user.id
    assert found.created_at is not None


async def test_get_missing_returns_none(uow: AuthSqlUnitOfWork) -> None:
    assert await uow.password_credentials.get_by_email(f"{uuid.uuid4().hex}@nowhere.test") is None


async def test_duplicate_email_raises_email_taken(uow: AuthSqlUnitOfWork) -> None:
    first, second = make_user(), make_user()
    uow.users.add(first)
    uow.users.add(second)
    await uow.flush()
    uow.password_credentials.add(make_password_credential(first))
    await uow.commit()

    uow.password_credentials.add(make_password_credential(second, email=first.email))
    with pytest.raises(DomainValidationError) as exc:
        await uow.commit()
    assert exc.value.code == "email_taken"


async def test_one_credential_per_user(uow: AuthSqlUnitOfWork) -> None:
    user = make_user()
    uow.users.add(user)
    await uow.flush()
    uow.password_credentials.add(make_password_credential(user))
    await uow.commit()

    uow.password_credentials.add(make_password_credential(user, email="other@example.test"))
    with pytest.raises(Exception):  # noqa: B017 - unique(user_id) has no domain error code
        await uow.commit()
