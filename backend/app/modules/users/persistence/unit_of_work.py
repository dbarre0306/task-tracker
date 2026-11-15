from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.persistence.repository import SqlUserRepository
from app.persistence.session import get_session
from app.persistence.unit_of_work import BaseSqlUnitOfWork


class UsersSqlUnitOfWork(BaseSqlUnitOfWork):
    def __init__(self, session: AsyncSession):
        super().__init__(session)
        self.users = SqlUserRepository(session)


def get_uow(session: AsyncSession = Depends(get_session)) -> UsersSqlUnitOfWork:
    return UsersSqlUnitOfWork(session)
