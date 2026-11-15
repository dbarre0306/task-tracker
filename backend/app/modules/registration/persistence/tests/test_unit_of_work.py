import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.registration.persistence.unit_of_work import RegistrationSqlUnitOfWork
from app.modules.users.domain.user import User
from app.persistence.session import get_sessionmaker
from app.shared.domain.errors import DomainValidationError
from tests.factories import make_password_credential, make_user

pytestmark = pytest.mark.db


async def test_failed_credential_insert_rolls_back_user(uow: RegistrationSqlUnitOfWork) -> None:
    taken = f"{uuid.uuid4().hex}@example.test"
    existing = make_user()
    uow.users.add(existing)
    await uow.flush()
    uow.password_credentials.add(make_password_credential(existing, email=taken))
    await uow.commit()

    newcomer = make_user()
    uow.users.add(newcomer)
    await uow.flush()
    uow.password_credentials.add(make_password_credential(newcomer, email=taken))
    with pytest.raises(DomainValidationError) as exc:
        await uow.commit()
    assert exc.value.code == "email_taken"

    session: AsyncSession
    async with get_sessionmaker()() as session:
        assert await session.get(User, newcomer.id) is None
