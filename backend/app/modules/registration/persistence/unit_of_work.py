from fastapi import Depends

from app.modules.auth.api import AuthApi
from app.modules.auth.api.dependencies import get_auth_api
from app.modules.users.api import UsersApi
from app.modules.users.api.dependencies import get_users_api


class RegistrationSqlUnitOfWork:
    """Registration owns no tables: it composes the users and auth apis over the request's
    shared session, which `get_session` commits once."""

    def __init__(self, users: UsersApi, auth: AuthApi):
        self.users = users
        self.auth = auth


def get_uow(
    users: UsersApi = Depends(get_users_api), auth: AuthApi = Depends(get_auth_api)
) -> RegistrationSqlUnitOfWork:
    return RegistrationSqlUnitOfWork(users, auth)
