"""Stand in for `AuthUnitOfWork.authorize` in a handler test, so it can focus on its own rules."""

import uuid

import pytest

from app.persistence.authorization import AuthUnitOfWork, check_role
from app.shared.actor import Actor
from app.shared.domain.permissions import Action, Role


class AuthorizeAs:
    """`authorize` for a caller whose role in every team is `role` (None: not a member).

    Applies the real `check_role`, so a test can show which roles a handler admits. Pass it to
    `fake_uow(..., authorize=authorize_as(role))`.
    """

    def __init__(self, role: Role | None) -> None:
        self.role = role

    async def __call__(self, actor: Actor, action: Action, *, team_id: uuid.UUID) -> None:
        check_role(self.role, action)


def authorize_as(role: Role | None) -> AuthorizeAs:
    return AuthorizeAs(role)


class AuthorizeSpy:
    """Records each `authorize` call and raises `error` when given one."""

    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.calls: list[tuple[Actor, Action, uuid.UUID]] = []

    async def __call__(self, actor: Actor, action: Action, *, team_id: uuid.UUID) -> None:
        self.calls.append((actor, action, team_id))
        if self.error is not None:
            raise self.error


def stub_authorize(monkeypatch: pytest.MonkeyPatch, error: Exception | None = None) -> AuthorizeSpy:
    """Replace `authorize` on every unit of work for the test.

    The spy is a callable object, not a function, so it isn't bound: `uow.authorize(...)` calls
    it without `self`.
    """
    spy = AuthorizeSpy(error)
    monkeypatch.setattr(AuthUnitOfWork, "authorize", spy)
    return spy
