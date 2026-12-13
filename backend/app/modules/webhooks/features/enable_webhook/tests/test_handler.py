import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from app.modules.webhooks.domain.webhook import Webhook
from app.modules.webhooks.features.enable_webhook import handler
from app.modules.webhooks.features.enable_webhook.handler import EnableWebhook
from app.modules.webhooks.features.enable_webhook.unit_of_work import EnableWebhookUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action, Role
from tests.helpers.authz import authorize_as, stub_authorize
from tests.helpers.uow import fake_uow

DISABLED_AT = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)
REASON = "3 deliveries in a row failed"


class FakeWebhooks:
    def __init__(self, hook: Webhook | None) -> None:
        self.hook = hook

    async def get(self, webhook_id: uuid.UUID) -> Webhook | None:
        return self.hook if self.hook is not None and self.hook.id == webhook_id else None


class FakeAudit:
    def __init__(self) -> None:
        self.entries: list[dict[str, Any]] = []

    async def __call__(self, **entry: Any) -> None:
        self.entries.append(entry)


def _disabled() -> Webhook:
    return Webhook(
        uuid.uuid4(),
        "https://hooks.example.com/tracker",
        "s3cret",
        ["task.created"],
        is_active=False,
        disabled_at=DISABLED_AT,
        disabled_reason=REASON,
        consecutive_failures=3,
    )


async def test_owner_enables_a_disabled_webhook(monkeypatch: pytest.MonkeyPatch) -> None:
    spy = stub_authorize(monkeypatch)
    actor, hook, audit = Actor(uuid.uuid4()), _disabled(), FakeAudit()
    uow = fake_uow(EnableWebhookUnitOfWork, webhooks=FakeWebhooks(hook), record_entry=audit)

    await handler.handle(EnableWebhook(hook.id), actor, uow)

    assert spy.calls == [(actor, Action.ORG_MANAGE, hook.org_id)]
    assert hook.is_active
    assert (hook.disabled_at, hook.disabled_reason, hook.consecutive_failures) == (None, None, 0)
    assert audit.entries == [
        {
            "org_id": hook.org_id,
            "actor_id": actor.user_id,
            "action": "webhook.enabled",
            "entity_type": "webhook",
            "entity_id": hook.id,
            "changes": {"before": {"disabled_reason": REASON}},
        }
    ]


async def test_an_active_webhook_is_left_alone_and_not_audited(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stub_authorize(monkeypatch)
    hook = Webhook(uuid.uuid4(), "https://hooks.example.com/t", "s", ["task.created"])
    hook.consecutive_failures = 2
    audit = FakeAudit()
    uow = fake_uow(EnableWebhookUnitOfWork, webhooks=FakeWebhooks(hook), record_entry=audit)

    await handler.handle(EnableWebhook(hook.id), Actor(uuid.uuid4()), uow)

    assert hook.consecutive_failures == 2
    assert audit.entries == []


async def test_missing_webhook_is_not_found_organization() -> None:
    uow = fake_uow(EnableWebhookUnitOfWork, webhooks=FakeWebhooks(None))

    with pytest.raises(NotFound) as caught:
        await handler.handle(EnableWebhook(uuid.uuid4()), Actor(uuid.uuid4()), uow)

    assert caught.value.message == NotFound("organization").message


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_enable(role: Role) -> None:
    hook = _disabled()
    uow = fake_uow(
        EnableWebhookUnitOfWork, webhooks=FakeWebhooks(hook), authorize=authorize_as(role)
    )

    with pytest.raises(PermissionDenied):
        await handler.handle(EnableWebhook(hook.id), Actor(uuid.uuid4()), uow)

    assert not hook.is_active
