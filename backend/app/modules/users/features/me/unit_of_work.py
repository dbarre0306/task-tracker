from app.modules.users.domain.repositories import UserRepository
from app.modules.users.persistence.repository import SqlUserRepository
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class MeUnitOfWork(UnitOfWork):
    @property
    def users(self) -> UserRepository:
        return self.repo(SqlUserRepository)


get_uow = uow_dependency(MeUnitOfWork)
