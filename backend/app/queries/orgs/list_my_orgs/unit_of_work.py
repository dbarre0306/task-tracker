from app.persistence.unit_of_work import UnitOfWork, uow_dependency
from app.queries.orgs.list_my_orgs.model import MyOrgsQuery
from app.queries.orgs.list_my_orgs.query import SqlMyOrgsQuery


class ListMyOrgsUnitOfWork(UnitOfWork):
    @property
    def my_orgs(self) -> MyOrgsQuery:
        return self.repo(SqlMyOrgsQuery)


get_uow = uow_dependency(ListMyOrgsUnitOfWork)
