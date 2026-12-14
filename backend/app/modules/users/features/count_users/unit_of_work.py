from app.modules.users.domain.repositories import UserRepository
from app.modules.users.persistence.repository import SqlUserRepository
from app.persistence.unit_of_work import UnitOfWork


class CountUsersUnitOfWork(UnitOfWork):
    @property
    def users(self) -> UserRepository:
        return self.repo(SqlUserRepository)
