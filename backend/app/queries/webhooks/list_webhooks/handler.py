import uuid
from dataclasses import dataclass

from app.queries.webhooks.list_webhooks.model import WebhookListItem
from app.queries.webhooks.list_webhooks.unit_of_work import ListWebhooksUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class ListWebhooks:
    org_id: uuid.UUID
    limit: int


@dataclass(frozen=True)
class WebhookPage:
    webhooks: list[WebhookListItem]
    has_more: bool


async def handle(cmd: ListWebhooks, actor: Actor, uow: ListWebhooksUnitOfWork) -> WebhookPage:
    """The org's webhooks, oldest first; only owners may list them."""
    await uow.authorize(actor, Action.ORG_MANAGE, org_id=cmd.org_id)
    hooks, has_more = await uow.webhook_list.list_for_org(cmd.org_id, limit=cmd.limit)
    return WebhookPage(hooks, has_more)
