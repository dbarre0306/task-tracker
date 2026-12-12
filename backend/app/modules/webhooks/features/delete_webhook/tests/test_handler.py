import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from app.modules.webhooks.domain.webhook import Webhook
from app.modules.webhooks.features.delete_webhook import handler
from app.modules.webhooks.features.delete_webhook.handler import DeleteWebhook
from app.modules.webhooks.features.delete_webhook.unit_of_work import DeleteWebhookUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action, Role
from tests.helpers.authz import authorize_as, stub_authorize
from tests.helpers.uow import fake_uow

NOW = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)
URL = "https://hooks.example.com/tracker"


class FakeWebhooks:
    def __init__(self, hook: Webhook | None) -> None:
        self.hook = hook

    async def get(self, webhook_id: uuid.UUID) -> Webhook | None:
        return self.hook if self.hook is not None and self.hook.id == webhook_id else None


class FakeDeliveries:
    def __init__(self) -> None:
        self.cancelled: list[tuple[uuid.UUID, str]] = []

    async def cancel_pending(self, webhook_id: uuid.UUID, reason: str) -> int:
        self.cancelled.append((webhook_id, reason))
        return 2


class FakeAudit:
    def __init__(self) -> None:
        self.entries: list[dict[str, Any]] = []

    async def __call__(self, **entry: Any) -> None:
        self.entries.append(entry)


def _hook() -> Webhook:
    return Webhook(uuid.uuid4(), URL, "s3cret", ["task.created"])


async def test_owner_deletes_and_pending_deliveries_are_cancelled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    spy = stub_authorize(monkeypatch)
    actor, hook = Actor(uuid.uuid4()), _hook()
    deliveries, audit = FakeDeliveries(), FakeAudit()
    uow = fake_uow(
        DeleteWebhookUnitOfWork,
        webhooks=FakeWebhooks(hook),
        deliveries=deliveries,
        record_entry=audit,
    )

    await handler.handle(DeleteWebhook(hook.id, NOW), actor, uow)

    assert spy.calls == [(actor, Action.ORG_MANAGE, hook.org_id)]
    assert hook.deleted_at == NOW
    assert deliveries.cancelled == [(hook.id, "webhook deleted")]
    assert audit.entries == [
        {
            "org_id": hook.org_id,
            "actor_id": actor.user_id,
            "action": "webhook.deleted",
            "entity_type": "webhook",
            "entity_id": hook.id,
            "changes": {"before": {"url": URL, "events": ["task.created"]}},
        }
    ]


async def test_missing_webhook_is_not_found_organization() -> None:
    uow = fake_uow(DeleteWebhookUnitOfWork, webhooks=FakeWebhooks(None))

    with pytest.raises(NotFound) as caught:
        await handler.handle(DeleteWebhook(uuid.uuid4(), NOW), Actor(uuid.uuid4()), uow)

    assert caught.value.message == NotFound("organization").message


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_delete(role: Role) -> None:
    hook, deliveries = _hook(), FakeDeliveries()
    uow = fake_uow(
        DeleteWebhookUnitOfWork,
        webhooks=FakeWebhooks(hook),
        deliveries=deliveries,
        authorize=authorize_as(role),
    )

    with pytest.raises(PermissionDenied):
        await handler.handle(DeleteWebhook(hook.id, NOW), Actor(uuid.uuid4()), uow)

    assert hook.deleted_at is None
    assert deliveries.cancelled == []
