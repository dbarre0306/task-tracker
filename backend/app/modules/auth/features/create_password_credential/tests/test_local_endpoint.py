import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.features.create_password_credential.local_endpoint import (
    create_password_credentials,
)
from app.modules.auth.persistence.repositories.password_credentials import (
    SqlPasswordCredentialRepository,
)
from app.persistence.session import commit_session, get_sessionmaker
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.db import insert_user

pytestmark = pytest.mark.db


async def test_stores_argon2_hash_and_flushes_without_committing(
    db_session: AsyncSession,
) -> None:
    user = await insert_user(db_session)
    await commit_session(db_session)

    await create_password_credentials(UnitOfWork(db_session), [(user.id, user.email)], "s3cretpass")

    stored = await SqlPasswordCredentialRepository(db_session).get_by_email(user.email)
    assert stored is not None  # flushed: visible in this session
    assert stored.user_id == user.id
    assert stored.password_hash != "s3cretpass"
    assert stored.password_hash.startswith("$argon2")
    async with get_sessionmaker()() as other:
        assert await SqlPasswordCredentialRepository(other).get_by_email(user.email) is None
