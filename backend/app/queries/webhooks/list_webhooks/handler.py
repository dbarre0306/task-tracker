import uuid
from dataclasses import dataclass

from app.queries.webhooks.list_webhooks.model import WebhookListItem
from app.queries.webhooks.list_webhooks.unit_of_work import ListWebhooksUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class ListWebhooks:
    team_id: uuid.UUID
    limit: int


@dataclass(frozen=True)
class WebhookPage:
    webhooks: list[WebhookListItem]
    has_more: bool


async def handle(cmd: ListWebhooks, actor: Actor, uow: ListWebhooksUnitOfWork) -> WebhookPage:
    """The team's webhooks, oldest first; only owners may list them."""
    await uow.authorize(actor, Action.TEAM_MANAGE, team_id=cmd.team_id)
    hooks, has_more = await uow.webhook_list.list_for_team(cmd.team_id, limit=cmd.limit)
    return WebhookPage(hooks, has_more)
