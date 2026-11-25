from app.modules.health.domain.repositories import HealthRepository
from app.modules.health.persistence.repositories import SqlHealthRepository
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class ReadinessUnitOfWork(UnitOfWork):
    @property
    def health(self) -> HealthRepository:
        return self.repo(SqlHealthRepository)


get_uow = uow_dependency(ReadinessUnitOfWork)
