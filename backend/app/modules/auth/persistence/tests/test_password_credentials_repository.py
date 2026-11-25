import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.persistence.repositories.password_credentials import (
    SqlPasswordCredentialRepository,
)
from app.persistence.session import commit_session
from app.persistence.unit_of_work import UnitOfWork
from app.shared.domain.errors import DomainValidationError
from tests.helpers.factories import make_password_credential, make_user

pytestmark = pytest.mark.db


async def test_add_then_get_by_email(uow: UnitOfWork, session: AsyncSession) -> None:
    user = make_user()
    session.add(user)
    await session.flush()
    credential = make_password_credential(user)
    uow.repo(SqlPasswordCredentialRepository).add(credential)
    await commit_session(session)

    found = await uow.repo(SqlPasswordCredentialRepository).get_by_email(credential.email)
    assert found is not None
    assert found.user_id == user.id
    assert found.created_at is not None


async def test_get_missing_returns_none(uow: UnitOfWork, session: AsyncSession) -> None:
    assert (
        await uow.repo(SqlPasswordCredentialRepository).get_by_email(
            f"{uuid.uuid4().hex}@nowhere.test"
        )
        is None
    )


async def test_duplicate_email_raises_email_taken(uow: UnitOfWork, session: AsyncSession) -> None:
    first, second = make_user(), make_user()
    session.add(first)
    session.add(second)
    await session.flush()
    uow.repo(SqlPasswordCredentialRepository).add(make_password_credential(first))
    await commit_session(session)

    uow.repo(SqlPasswordCredentialRepository).add(
        make_password_credential(second, email=first.email)
    )
    with pytest.raises(DomainValidationError) as exc:
        await commit_session(session)
    assert exc.value.code == "email_taken"


async def test_one_credential_per_user(uow: UnitOfWork, session: AsyncSession) -> None:
    user = make_user()
    session.add(user)
    await session.flush()
    uow.repo(SqlPasswordCredentialRepository).add(make_password_credential(user))
    await commit_session(session)

    uow.repo(SqlPasswordCredentialRepository).add(
        make_password_credential(user, email="other@example.test")
    )
    with pytest.raises(Exception):  # noqa: B017 - unique(user_id) has no domain error code
        await commit_session(session)
