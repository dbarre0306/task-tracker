"""Org-scoped authorization: the caller's role in an org decides what they may do.

The role is read from the orgs module's `memberships` table by name, in SQL, rather than by
importing `orgs`, which would make `app.persistence` depend on a module. It is the one place
outside `orgs` that reads that table; `tests/test_authorization.py` runs the query against the
migrated schema, so a rename there fails loudly.
"""

import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.unit_of_work import UnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action, Role

_ROLE_IN_ORG = text("SELECT role FROM memberships WHERE user_id = :user_id AND org_id = :org_id")


class SqlOrgRoles:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> Role | None:
        """The user's role in the org, or None if they are not a member."""
        role = await self._session.scalar(_ROLE_IN_ORG, {"user_id": user_id, "org_id": org_id})
        return Role(role) if role is not None else None


def check_role(role: Role | None, action: Action) -> None:
    """Raise unless `role` may perform `action`.

    Non-members get `NotFound`, identical for a missing org, so existence isn't leaked.
    """
    if role is None:
        raise NotFound("organization")
    if not role.can(action):
        raise PermissionDenied()


class AuthUnitOfWork(UnitOfWork):
    """A unit of work for org-scoped slices: `authorize` checks the caller's role in an org."""

    async def authorize(self, actor: Actor, action: Action, *, org_id: uuid.UUID) -> None:
        """A handler's first step; raises `NotFound("organization")` or `PermissionDenied`."""
        check_role(await self.repo(SqlOrgRoles).get(actor.user_id, org_id), action)
