"""Read side of the caller's team list: memberships joined to the teams they are in."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.teams.persistence.tables import memberships, teams
from app.persistence.keyset import after, encode_cursor, parse_cursor
from app.queries.teams.list_my_teams.model import TeamListItem


class SqlMyTeamsQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_for_user(
        self, user_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[TeamListItem], str]:
        # Neither table has `deleted_at`, so there is nothing to filter by hand. Names are not
        # unique, so the id breaks ties and no team is skipped or repeated between pages.
        stmt = (
            select(teams.c.id, teams.c.name, teams.c.slug, memberships.c.role)
            .select_from(teams.join(memberships, memberships.c.team_id == teams.c.id))
            .where(memberships.c.user_id == user_id)
            .order_by(teams.c.name, teams.c.id)
            .limit(limit + 1)
        )
        if cursor:
            name, team_id = parse_cursor(cursor, str, uuid.UUID)
            stmt = stmt.where(after([teams.c.name, teams.c.id], [name, team_id], [False, False]))
        rows = (await self._session.execute(stmt)).mappings().all()
        page = [TeamListItem(**row) for row in rows[:limit]]
        if len(rows) <= limit:
            return page, ""
        last = page[-1]
        return page, encode_cursor([last.name, str(last.id)])
