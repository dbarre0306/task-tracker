import uuid

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.teams.domain.membership import Membership
from app.modules.teams.domain.team import Team
from app.modules.teams.persistence.tables import memberships, teams
from app.shared.domain.permissions import Role


class SqlTeamRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, team: Team) -> None:
        self._session.add(team)
        await self._session.flush()

    async def get(self, team_id: uuid.UUID) -> Team | None:
        return await self._session.get(Team, team_id)

    async def lock(self, team_id: uuid.UUID) -> bool:
        stmt = select(teams.c.id).where(teams.c.id == team_id).with_for_update()
        return (await self._session.execute(stmt)).scalar_one_or_none() is not None


class SqlMembershipRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, membership: Membership) -> None:
        self._session.add(membership)
        await self._session.flush()

    async def remove(self, membership: Membership) -> None:
        await self._session.delete(membership)
        await self._session.flush()

    async def get(self, user_id: uuid.UUID, team_id: uuid.UUID) -> Membership | None:
        stmt = select(Membership).where(
            memberships.c.user_id == user_id, memberships.c.team_id == team_id
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def lock(self, user_id: uuid.UUID, team_id: uuid.UUID) -> Membership | None:
        stmt = (
            select(Membership)
            .where(memberships.c.user_id == user_id, memberships.c.team_id == team_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def owns_any_team(self, user_id: uuid.UUID) -> bool:
        stmt = select(
            exists().where(memberships.c.user_id == user_id, memberships.c.role == Role.OWNER)
        )
        return bool((await self._session.execute(stmt)).scalar_one())

    async def lock_owners(self, team_id: uuid.UUID) -> list[Membership]:
        stmt = (
            select(Membership)
            .where(memberships.c.team_id == team_id, memberships.c.role == Role.OWNER)
            .order_by(memberships.c.id)
            .with_for_update()
        )
        return list((await self._session.execute(stmt)).scalars())
