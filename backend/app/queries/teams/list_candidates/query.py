"""Read side of the people an owner can add to a team: its workspace's users minus its members."""

import uuid

from sqlalchemy import ColumnElement, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.teams.persistence.tables import memberships, teams
from app.modules.users.persistence.tables import users
from app.queries.teams.list_candidates.model import Candidate


def in_teams_workspace(team_id: uuid.UUID) -> ColumnElement[bool]:
    """The user belongs to the same workspace as the team."""
    team_workspace = select(teams.c.workspace_id).where(teams.c.id == team_id)
    return users.c.workspace_id == team_workspace.scalar_subquery()


def is_member(team_id: uuid.UUID) -> ColumnElement[bool]:
    """The user already holds a membership in the team."""
    return exists().where(memberships.c.user_id == users.c.id, memberships.c.team_id == team_id)


def matches_text(text: str) -> ColumnElement[bool]:
    """The name or email holds `text`, ignoring case; `%` and `_` match literally."""
    return or_(
        *(column.icontains(text, autoescape=True) for column in (users.c.full_name, users.c.email))
    )


def filter_conditions(team_id: uuid.UUID, text: str) -> list[ColumnElement[bool]]:
    """Active users of the team's workspace not in it yet, narrowed by `text` when there is one."""
    conditions = [in_teams_workspace(team_id), users.c.is_active.is_(True), ~is_member(team_id)]
    if text:
        conditions.append(matches_text(text))
    return conditions


class SqlCandidateListQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_for_team(
        self, team_id: uuid.UUID, *, text: str, limit: int
    ) -> tuple[list[Candidate], bool]:
        # Neither `users` nor `teams` has `deleted_at`, so there is nothing to filter.
        stmt = (
            select(users.c.id.label("user_id"), users.c.email, users.c.full_name)
            .where(*filter_conditions(team_id, text))
            # Emails are unique, so ending on the email makes the order total.
            .order_by(func.lower(users.c.full_name), users.c.email)
            .limit(limit + 1)
        )
        rows = (await self._session.execute(stmt)).mappings().all()
        return [Candidate(**row) for row in rows[:limit]], len(rows) > limit
