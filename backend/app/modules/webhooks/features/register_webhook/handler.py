import secrets
import uuid
from dataclasses import dataclass

from app.modules.webhooks.domain.url_policy import check_url
from app.modules.webhooks.domain.webhook import Webhook
from app.modules.webhooks.features.register_webhook.unit_of_work import (
    RegisterWebhookUnitOfWork,
)
from app.shared.actor import Actor
from app.shared.domain.errors import DomainValidationError
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class RegisterWebhook:
    org_id: uuid.UUID
    url: str
    events: tuple[str, ...]
    allowed_hosts: tuple[str, ...]
    """Demo `host:port`s the URL may use despite the address rules (`WEBHOOK_ALLOWED_HOSTS`)."""


def new_secret() -> str:
    """The key the webhook's deliveries are signed with: 32 random bytes, URL-safe text."""
    return secrets.token_urlsafe(32)


async def record_webhook_created(
    uow: RegisterWebhookUnitOfWork, actor: Actor, hook: Webhook
) -> None:
    """Audit that the actor registered the webhook; the secret is never written to the log."""
    await uow.record_entry(
        org_id=hook.org_id,
        actor_id=actor.user_id,
        action="webhook.created",
        entity_type="webhook",
        entity_id=hook.id,
        changes={"after": {"url": hook.url, "events": hook.events}},
    )


async def handle(cmd: RegisterWebhook, actor: Actor, uow: RegisterWebhookUnitOfWork) -> Webhook:
    """Register a webhook for the org's chosen events, audited; only owners may.

    The URL must pass the URL policy (https, port 443, not a private address, ...), else
    `invalid_webhook_url` says why. The returned webhook carries its new secret, which the
    caller shows once: no other method returns it.
    """
    await uow.authorize(actor, Action.ORG_MANAGE, org_id=cmd.org_id)
    reason = check_url(cmd.url, cmd.allowed_hosts)
    if reason is not None:
        raise DomainValidationError("invalid_webhook_url", reason)
    events = list(dict.fromkeys(cmd.events))  # duplicates dropped, order kept
    hook = Webhook(org_id=cmd.org_id, url=cmd.url, secret=new_secret(), events=events)
    await uow.webhooks.add(hook)
    await record_webhook_created(uow, actor, hook)
    return hook
