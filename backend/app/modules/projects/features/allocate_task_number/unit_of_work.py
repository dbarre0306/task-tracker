from app.modules.projects.domain.repositories import ProjectRepository
from app.modules.projects.persistence.repositories import SqlProjectRepository
from app.persistence.unit_of_work import UnitOfWork


class AllocateTaskNumberUnitOfWork(UnitOfWork):
    @property
    def projects(self) -> ProjectRepository:
        return self.repo(SqlProjectRepository)
