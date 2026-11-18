import pytest

from app.modules.auth.persistence.unit_of_work import AuthSqlUnitOfWork
from app.persistence.session import commit_session
from tests.helpers.factories import make_password_credential, make_user

pytestmark = pytest.mark.db


async def test_auth_uow_reads_user_through_api_and_credential_through_repository(
    uow: AuthSqlUnitOfWork,
) -> None:
    user = make_user()
    uow.session.add(user)
    await uow.session.flush()
    credential = make_password_credential(user)
    uow.password_credentials.add(credential)
    await commit_session(uow.session)

    found = await uow.password_credentials.get_by_email(user.email)
    assert found is not None
    assert found.user_id == user.id
    info = await uow.users.get(user.id)
    assert info is not None
    assert info.id == user.id
