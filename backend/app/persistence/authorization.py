"""Team-scoped authorization: the caller's role in a team decides what they may do.

The role is read from the teams module's `memberships` table by name, in SQL, rather than by
importing `teams`, which would make `app.persistence` depend on a module. It is the one place
outside `teams` that reads that table; `tests/test_authorization.py` runs the query against the
migrated schema, so a rename there fails loudly.
"""

import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.unit_of_work import UnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action, Role

_ROLE_IN_TEAM = text("SELECT role FROM memberships WHERE user_id = :user_id AND team_id = :team_id")


class SqlTeamRoles:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, user_id: uuid.UUID, team_id: uuid.UUID) -> Role | None:
        """The user's role in the team, or None if they are not a member."""
        role = await self._session.scalar(_ROLE_IN_TEAM, {"user_id": user_id, "team_id": team_id})
        return Role(role) if role is not None else None


def check_role(role: Role | None, action: Action) -> None:
    """Raise unless `role` may perform `action`.

    Non-members get `NotFound`, identical for a missing team, so existence isn't leaked.
    """
    if role is None:
        raise NotFound("team")
    if not role.can(action):
        raise PermissionDenied()


class AuthUnitOfWork(UnitOfWork):
    """A unit of work for team-scoped slices: `authorize` checks the caller's role in a team."""

    async def authorize(self, actor: Actor, action: Action, *, team_id: uuid.UUID) -> None:
        """A handler's first step; raises `NotFound("team")` or `PermissionDenied`."""
        check_role(await self.repo(SqlTeamRoles).get(actor.user_id, team_id), action)
