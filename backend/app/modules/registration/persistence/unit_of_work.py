from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.persistence.repositories.password_credentials import (
    SqlPasswordCredentialRepository,
)
from app.modules.users.persistence.repository import SqlUserRepository
from app.persistence.session import get_session
from app.persistence.unit_of_work import BaseSqlUnitOfWork


class RegistrationSqlUnitOfWork(BaseSqlUnitOfWork):
    def __init__(self, session: AsyncSession):
        super().__init__(session)
        self.users = SqlUserRepository(session)
        self.password_credentials = SqlPasswordCredentialRepository(session)


def get_uow(session: AsyncSession = Depends(get_session)) -> RegistrationSqlUnitOfWork:
    return RegistrationSqlUnitOfWork(session)
