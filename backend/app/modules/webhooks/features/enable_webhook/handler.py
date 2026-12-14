import uuid
from dataclasses import dataclass

from app.modules.webhooks.features.enable_webhook.unit_of_work import EnableWebhookUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class EnableWebhook:
    webhook_id: uuid.UUID


async def handle(cmd: EnableWebhook, actor: Actor, uow: EnableWebhookUnitOfWork) -> None:
    """Turn a webhook the worker disabled back on, audited; only owners may.

    It starts over: no disabled state and no failures counted, so new events queue deliveries
    again (deliveries cancelled when it was disabled stay failed). An active webhook is left as
    it is, unaudited. A missing or deleted webhook and one in a team the actor is not in give
    the same `NotFound`, so ids don't leak existence.
    """
    hook = await uow.webhooks.get(cmd.webhook_id)
    if hook is None:
        raise NotFound("team")
    await uow.authorize(actor, Action.TEAM_MANAGE, team_id=hook.team_id)
    if hook.is_active:
        return
    disabled_reason = hook.disabled_reason
    hook.enable()
    await uow.record_entry(
        team_id=hook.team_id,
        actor_id=actor.user_id,
        action="webhook.enabled",
        entity_type="webhook",
        entity_id=hook.id,
        changes={"before": {"disabled_reason": disabled_reason}},
    )
