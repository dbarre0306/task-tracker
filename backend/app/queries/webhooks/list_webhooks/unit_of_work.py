from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.queries.webhooks.list_webhooks.model import WebhookListQuery
from app.queries.webhooks.list_webhooks.query import SqlWebhookListQuery


class ListWebhooksUnitOfWork(AuthUnitOfWork):
    @property
    def webhook_list(self) -> WebhookListQuery:
        return self.repo(SqlWebhookListQuery)


get_uow = uow_dependency(ListWebhooksUnitOfWork)
