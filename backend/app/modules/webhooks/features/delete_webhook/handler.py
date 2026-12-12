import uuid
from dataclasses import dataclass
from datetime import datetime

from app.modules.webhooks.domain.webhook import Webhook
from app.modules.webhooks.domain.webhook_delivery import CANCELLED_DELETED
from app.modules.webhooks.features.delete_webhook.unit_of_work import DeleteWebhookUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class DeleteWebhook:
    webhook_id: uuid.UUID
    deleted_at: datetime


async def record_webhook_deleted(uow: DeleteWebhookUnitOfWork, actor: Actor, hook: Webhook) -> None:
    """Audit that the actor deleted the webhook, and what it was."""
    await uow.record_entry(
        org_id=hook.org_id,
        actor_id=actor.user_id,
        action="webhook.deleted",
        entity_type="webhook",
        entity_id=hook.id,
        changes={"before": {"url": hook.url, "events": hook.events}},
    )


async def handle(cmd: DeleteWebhook, actor: Actor, uow: DeleteWebhookUnitOfWork) -> None:
    """Delete the webhook, audited; only owners may.

    It is hidden, not removed, so its delivery history stays. Deliveries still waiting are
    cancelled (`failed`, "webhook deleted"); one being sent right now finishes. A missing or
    already deleted webhook and one in an org the actor is not in give the same `NotFound`, so
    ids don't leak existence.
    """
    hook = await uow.webhooks.get(cmd.webhook_id)
    if hook is None:
        raise NotFound("organization")
    await uow.authorize(actor, Action.ORG_MANAGE, org_id=hook.org_id)
    hook.soft_delete(cmd.deleted_at)
    await uow.deliveries.cancel_pending(hook.id, CANCELLED_DELETED)
    await record_webhook_deleted(uow, actor, hook)
