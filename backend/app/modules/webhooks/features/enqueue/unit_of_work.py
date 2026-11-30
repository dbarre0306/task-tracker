from app.modules.webhooks.domain.repositories import DeliveryRepository, WebhookRepository
from app.modules.webhooks.persistence.repositories import (
    SqlDeliveryRepository,
    SqlWebhookRepository,
)
from app.persistence.unit_of_work import UnitOfWork


class EnqueueUnitOfWork(UnitOfWork):
    @property
    def webhooks(self) -> WebhookRepository:
        return self.repo(SqlWebhookRepository)

    @property
    def deliveries(self) -> DeliveryRepository:
        return self.repo(SqlDeliveryRepository)
