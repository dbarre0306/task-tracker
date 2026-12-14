"""Read side of opening one team."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.teams.persistence.tables import teams
from app.queries.teams.get_team.model import TeamDetail


class SqlTeamDetailQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, team_id: uuid.UUID) -> TeamDetail | None:
        # `teams` has no `deleted_at`, so there is nothing to filter by hand.
        stmt = select(teams.c.id, teams.c.name, teams.c.slug).where(teams.c.id == team_id)
        row = (await self._session.execute(stmt)).mappings().one_or_none()
        return TeamDetail(**row) if row is not None else None
