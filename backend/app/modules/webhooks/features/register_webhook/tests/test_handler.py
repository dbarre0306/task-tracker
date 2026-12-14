import uuid
from typing import Any

import pytest

from app.modules.webhooks.domain.webhook import Webhook
from app.modules.webhooks.features.register_webhook import handler
from app.modules.webhooks.features.register_webhook.handler import RegisterWebhook
from app.modules.webhooks.features.register_webhook.unit_of_work import (
    RegisterWebhookUnitOfWork,
)
from app.shared.actor import Actor
from app.shared.domain.errors import DomainValidationError, PermissionDenied
from app.shared.domain.permissions import Action, Role
from tests.helpers.authz import authorize_as, stub_authorize
from tests.helpers.uow import fake_uow

URL = "https://hooks.example.com/tracker"


class FakeWebhooks:
    def __init__(self) -> None:
        self.added: list[Webhook] = []

    async def add(self, hook: Webhook) -> None:
        self.added.append(hook)


class FakeAudit:
    def __init__(self) -> None:
        self.entries: list[dict[str, Any]] = []

    async def __call__(self, **entry: Any) -> None:
        self.entries.append(entry)


def _cmd(
    url: str = URL,
    events: tuple[str, ...] = ("task.created",),
    allowed_hosts: tuple[str, ...] = (),
) -> RegisterWebhook:
    return RegisterWebhook(uuid.UUID(int=1), url, events, allowed_hosts)


async def test_owner_registers_with_a_fresh_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    spy = stub_authorize(monkeypatch)
    actor = Actor(uuid.uuid4())
    hooks, audit = FakeWebhooks(), FakeAudit()
    uow = fake_uow(RegisterWebhookUnitOfWork, webhooks=hooks, record_entry=audit)

    hook = await handler.handle(_cmd(events=("task.created", "comment.created")), actor, uow)

    assert spy.calls == [(actor, Action.TEAM_MANAGE, uuid.UUID(int=1))]
    assert hooks.added == [hook]
    assert (hook.team_id, hook.url, hook.events) == (
        uuid.UUID(int=1),
        URL,
        ["task.created", "comment.created"],
    )
    assert hook.is_active is True
    assert len(hook.secret) >= 43


async def test_each_webhook_gets_its_own_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)
    uow = fake_uow(RegisterWebhookUnitOfWork, webhooks=FakeWebhooks(), record_entry=FakeAudit())

    first = await handler.handle(_cmd(), Actor(uuid.uuid4()), uow)
    second = await handler.handle(_cmd(), Actor(uuid.uuid4()), uow)

    assert first.secret != second.secret


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_register(role: Role) -> None:
    hooks = FakeWebhooks()
    uow = fake_uow(
        RegisterWebhookUnitOfWork,
        webhooks=hooks,
        record_entry=FakeAudit(),
        authorize=authorize_as(role),
    )

    with pytest.raises(PermissionDenied):
        await handler.handle(_cmd(), Actor(uuid.uuid4()), uow)
    assert hooks.added == []


async def test_blocked_url_is_invalid_webhook_url(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)
    hooks, audit = FakeWebhooks(), FakeAudit()
    uow = fake_uow(RegisterWebhookUnitOfWork, webhooks=hooks, record_entry=audit)

    with pytest.raises(DomainValidationError) as caught:
        await handler.handle(_cmd(url="https://10.0.0.1/x"), Actor(uuid.uuid4()), uow)

    assert caught.value.code == "invalid_webhook_url"
    assert caught.value.message == "URL must not point to a private or reserved address."
    assert (hooks.added, audit.entries) == ([], [])


async def test_allowlisted_url_is_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)
    uow = fake_uow(RegisterWebhookUnitOfWork, webhooks=FakeWebhooks(), record_entry=FakeAudit())
    cmd = _cmd(url="http://webhook-receiver:8080/hook", allowed_hosts=("webhook-receiver:8080",))

    hook = await handler.handle(cmd, Actor(uuid.uuid4()), uow)

    assert hook.url == "http://webhook-receiver:8080/hook"


async def test_duplicate_events_are_stored_once_in_given_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stub_authorize(monkeypatch)
    uow = fake_uow(RegisterWebhookUnitOfWork, webhooks=FakeWebhooks(), record_entry=FakeAudit())
    events = ("task.updated", "task.created", "task.updated")

    hook = await handler.handle(_cmd(events=events), Actor(uuid.uuid4()), uow)

    assert hook.events == ["task.updated", "task.created"]


async def test_audit_entry_has_url_and_events_but_not_the_secret(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stub_authorize(monkeypatch)
    actor, audit = Actor(uuid.uuid4()), FakeAudit()
    uow = fake_uow(RegisterWebhookUnitOfWork, webhooks=FakeWebhooks(), record_entry=audit)

    hook = await handler.handle(_cmd(), actor, uow)

    assert audit.entries == [
        {
            "team_id": uuid.UUID(int=1),
            "actor_id": actor.user_id,
            "action": "webhook.created",
            "entity_type": "webhook",
            "entity_id": hook.id,
            "changes": {"after": {"url": URL, "events": ["task.created"]}},
        }
    ]
    assert hook.secret not in repr(audit.entries)
