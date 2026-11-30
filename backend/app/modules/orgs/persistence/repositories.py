import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.organization import Organization
from app.modules.orgs.persistence.tables import memberships, organizations


class SqlOrganizationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def add(self, org: Organization) -> None:
        self._session.add(org)

    async def get(self, org_id: uuid.UUID) -> Organization | None:
        stmt = select(Organization).where(organizations.c.id == org_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()


class SqlMembershipRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def add(self, membership: Membership) -> None:
        self._session.add(membership)

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> Membership | None:
        stmt = select(Membership).where(
            memberships.c.user_id == user_id, memberships.c.org_id == org_id
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()
