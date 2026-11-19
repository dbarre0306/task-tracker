from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.persistence.repositories.password_credentials import (
    SqlPasswordCredentialRepository,
)
from app.modules.auth.persistence.repositories.refresh_tokens import SqlRefreshTokenRepository
from app.modules.users.api import UsersApi
from app.modules.users.api.dependencies import SqlUsersApi, get_users_api
from app.persistence.session import SessionDep
from app.persistence.unit_of_work import BaseSqlUnitOfWork


class AuthSqlUnitOfWork(BaseSqlUnitOfWork):
    def __init__(self, session: AsyncSession, users: UsersApi):
        super().__init__(session)
        self.users = users
        self.password_credentials = SqlPasswordCredentialRepository(session)
        self.refresh_tokens = SqlRefreshTokenRepository(session)


def get_uow(session: SessionDep, users: UsersApi = Depends(get_users_api)) -> AuthSqlUnitOfWork:
    return AuthSqlUnitOfWork(session, users)


def build_uow(session: AsyncSession) -> AuthSqlUnitOfWork:
    """An auth unit of work for callers that already hold the request's session (the auth api)."""
    return AuthSqlUnitOfWork(session, SqlUsersApi(session))
