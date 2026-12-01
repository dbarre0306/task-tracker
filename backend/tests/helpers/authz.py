"""Stand in for `authorize` in a handler test, so it can focus on the handler's own rules."""

import uuid
from typing import Any

import pytest

from app.shared.actor import Actor
from app.shared.domain.permissions import Action


class AuthorizeSpy:
    """Records each `authorize` call and raises `error` when given one."""

    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.calls: list[tuple[Actor, Action, uuid.UUID]] = []

    async def __call__(self, uow: Any, actor: Actor, action: Action, *, org_id: uuid.UUID) -> None:
        self.calls.append((actor, action, org_id))
        if self.error is not None:
            raise self.error


def stub_authorize(
    monkeypatch: pytest.MonkeyPatch, handler_module: object, error: Exception | None = None
) -> AuthorizeSpy:
    """Replace the `authorize` the handler module imported."""
    spy = AuthorizeSpy(error)
    monkeypatch.setattr(handler_module, "authorize", spy)
    return spy
