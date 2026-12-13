from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.queries.webhooks.list_deliveries.model import DeliveriesQuery
from app.queries.webhooks.list_deliveries.query import SqlDeliveriesQuery


class ListDeliveriesUnitOfWork(AuthUnitOfWork):
    @property
    def deliveries(self) -> DeliveriesQuery:
        return self.repo(SqlDeliveriesQuery)


get_uow = uow_dependency(ListDeliveriesUnitOfWork)
