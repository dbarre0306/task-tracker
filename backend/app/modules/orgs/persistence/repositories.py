import uuid

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.organization import Organization
from app.modules.orgs.persistence.tables import memberships, organizations
from app.shared.domain.permissions import Role


class SqlOrganizationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, org: Organization) -> None:
        self._session.add(org)
        await self._session.flush()

    async def get(self, org_id: uuid.UUID) -> Organization | None:
        return await self._session.get(Organization, org_id)

    async def lock(self, org_id: uuid.UUID) -> bool:
        stmt = select(organizations.c.id).where(organizations.c.id == org_id).with_for_update()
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

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> Membership | None:
        stmt = select(Membership).where(
            memberships.c.user_id == user_id, memberships.c.org_id == org_id
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def lock(self, user_id: uuid.UUID, org_id: uuid.UUID) -> Membership | None:
        stmt = (
            select(Membership)
            .where(memberships.c.user_id == user_id, memberships.c.org_id == org_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def owns_any_org(self, user_id: uuid.UUID) -> bool:
        stmt = select(
            exists().where(memberships.c.user_id == user_id, memberships.c.role == Role.OWNER)
        )
        return bool((await self._session.execute(stmt)).scalar_one())

    async def lock_owners(self, org_id: uuid.UUID) -> list[Membership]:
        stmt = (
            select(Membership)
            .where(memberships.c.org_id == org_id, memberships.c.role == Role.OWNER)
            .order_by(memberships.c.id)
            .with_for_update()
        )
        return list((await self._session.execute(stmt)).scalars())
