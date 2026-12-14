"""Read side of the team's member list: memberships joined to the users who hold them."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.teams.persistence.tables import memberships
from app.modules.users.persistence.tables import users
from app.queries.teams.list_members.model import Member


class SqlMemberListQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_for_team(self, team_id: uuid.UUID) -> list[Member]:
        # Neither table has `deleted_at`, so there is nothing to filter by hand.
        stmt = (
            select(
                memberships.c.user_id,
                users.c.email,
                users.c.full_name,
                memberships.c.role,
                memberships.c.wip_limit,
            )
            .select_from(memberships.join(users, users.c.id == memberships.c.user_id))
            .where(memberships.c.team_id == team_id)
            .order_by(memberships.c.created_at, memberships.c.id)
        )
        return [Member(**row) for row in (await self._session.execute(stmt)).mappings()]
