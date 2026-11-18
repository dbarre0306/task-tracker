from app.modules.webhooks.domain.webhook import Webhook
from app.modules.webhooks.domain.webhook_delivery import WebhookDelivery
from app.modules.webhooks.persistence.tables import webhook_deliveries, webhooks
from app.persistence.metadata import mapper_registry

_started = False


def start_mappers() -> None:
    """Idempotently map the webhooks module's entities."""
    global _started
    if _started:
        return
    _started = True
    mapper_registry.map_imperatively(Webhook, webhooks)
    mapper_registry.map_imperatively(WebhookDelivery, webhook_deliveries)
