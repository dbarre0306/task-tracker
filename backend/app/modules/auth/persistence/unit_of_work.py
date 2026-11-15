from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.persistence.repositories.password_credentials import (
    SqlPasswordCredentialRepository,
)
from app.modules.auth.persistence.repositories.refresh_tokens import SqlRefreshTokenRepository
from app.modules.users.persistence.repository import SqlUserRepository
from app.persistence.session import get_session
from app.persistence.unit_of_work import BaseSqlUnitOfWork


class AuthSqlUnitOfWork(BaseSqlUnitOfWork):
    def __init__(self, session: AsyncSession):
        super().__init__(session)
        self.users = SqlUserRepository(session)
        self.password_credentials = SqlPasswordCredentialRepository(session)
        self.refresh_tokens = SqlRefreshTokenRepository(session)


def get_uow(session: AsyncSession = Depends(get_session)) -> AuthSqlUnitOfWork:
    return AuthSqlUnitOfWork(session)
