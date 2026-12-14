from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.queries.dashboard.get_dashboard.model import DashboardQuery
from app.queries.dashboard.get_dashboard.query import SqlDashboardQuery


class GetDashboardUnitOfWork(AuthUnitOfWork):
    @property
    def dashboard(self) -> DashboardQuery:
        return self.repo(SqlDashboardQuery)


get_uow = uow_dependency(GetDashboardUnitOfWork)
