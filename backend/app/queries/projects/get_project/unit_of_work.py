from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.queries.projects.get_project.model import ProjectDetailQuery
from app.queries.projects.get_project.query import SqlProjectDetailQuery


class GetProjectUnitOfWork(AuthUnitOfWork):
    @property
    def project_detail(self) -> ProjectDetailQuery:
        return self.repo(SqlProjectDetailQuery)


get_uow = uow_dependency(GetProjectUnitOfWork)
