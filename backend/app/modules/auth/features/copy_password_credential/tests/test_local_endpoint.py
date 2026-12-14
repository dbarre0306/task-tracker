import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.features.copy_password_credential.local_endpoint import (
    copy_password_credential,
)
from app.modules.auth.persistence.repositories.password_credentials import (
    SqlPasswordCredentialRepository,
)
from app.persistence.unit_of_work import UnitOfWork
from app.shared.security import hash_password, verify_password
from tests.helpers.db import insert_user
from tests.helpers.factories import make_password_credential

pytestmark = pytest.mark.db


async def test_the_copy_signs_in_with_the_same_password(db_session: AsyncSession) -> None:
    source = await insert_user(db_session)
    db_session.add(make_password_credential(source, password_hash=hash_password("s3cretpass")))
    target = await insert_user(db_session)

    await copy_password_credential(UnitOfWork(db_session), source.id, target.id, target.email)

    credential = await SqlPasswordCredentialRepository(db_session).get_by_email(target.email)
    assert credential is not None
    assert credential.user_id == target.id
    assert verify_password("s3cretpass", credential.password_hash)
