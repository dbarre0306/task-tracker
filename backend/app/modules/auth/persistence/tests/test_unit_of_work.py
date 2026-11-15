import pytest

from app.modules.auth.persistence.unit_of_work import AuthSqlUnitOfWork
from tests.factories import make_password_credential, make_user

pytestmark = pytest.mark.db


async def test_auth_uow_commits_user_and_credential_together(uow: AuthSqlUnitOfWork) -> None:
    user = make_user()
    uow.users.add(user)
    await uow.flush()
    credential = make_password_credential(user)
    uow.password_credentials.add(credential)
    await uow.commit()

    found = await uow.password_credentials.get_by_email(user.email)
    assert found is not None
    assert found.user_id == user.id
    assert await uow.users.get(user.id) is user
