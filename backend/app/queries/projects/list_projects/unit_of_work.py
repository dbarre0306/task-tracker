from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.queries.projects.list_projects.model import ProjectListQuery
from app.queries.projects.list_projects.query import SqlProjectListQuery


class ListProjectsUnitOfWork(AuthUnitOfWork):
    @property
    def project_list(self) -> ProjectListQuery:
        return self.repo(SqlProjectListQuery)


get_uow = uow_dependency(ListProjectsUnitOfWork)
