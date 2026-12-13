from app.modules.webhooks.domain.repositories import DeliveryRepository, WebhookRepository
from app.modules.webhooks.persistence.repositories import (
    SqlDeliveryRepository,
    SqlWebhookRepository,
)
from app.persistence.unit_of_work import UnitOfWork


class DeliverWebhooksUnitOfWork(UnitOfWork):
    """The worker's repositories. No `get_uow`: the worker has no RPC endpoint, and builds
    this on sessions it opens and commits itself."""

    @property
    def deliveries(self) -> DeliveryRepository:
        return self.repo(SqlDeliveryRepository)

    @property
    def webhooks(self) -> WebhookRepository:
        return self.repo(SqlWebhookRepository)
