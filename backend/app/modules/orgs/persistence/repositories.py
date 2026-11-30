import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.org_with_role import OrgWithRole
from app.modules.orgs.domain.organization import Organization
from app.modules.orgs.persistence.tables import memberships, organizations
from app.persistence.keyset import after, decode_cursor, encode_cursor
from app.shared.domain.errors import DomainValidationError
from app.shared.domain.permissions import Role


class SqlOrganizationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, org: Organization) -> None:
        self._session.add(org)
        await self._session.flush()

    async def get(self, org_id: uuid.UUID) -> Organization | None:
        stmt = select(Organization).where(organizations.c.id == org_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()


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

    async def list_for_org(self, org_id: uuid.UUID) -> list[Membership]:
        stmt = (
            select(Membership)
            .where(memberships.c.org_id == org_id)
            .order_by(memberships.c.created_at, memberships.c.id)
        )
        return list((await self._session.execute(stmt)).scalars())

    async def lock_owners(self, org_id: uuid.UUID) -> list[Membership]:
        stmt = (
            select(Membership)
            .where(memberships.c.org_id == org_id, memberships.c.role == Role.OWNER)
            .order_by(memberships.c.id)
            .with_for_update()
        )
        return list((await self._session.execute(stmt)).scalars())

    async def list_for_user(
        self, user_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[OrgWithRole], str]:
        stmt = (
            select(Organization, memberships.c.role)
            .join(memberships, memberships.c.org_id == organizations.c.id)
            .where(memberships.c.user_id == user_id)
            .order_by(organizations.c.name, organizations.c.id)
            .limit(limit + 1)
        )
        if cursor:
            name, org_id = _parse_cursor(cursor)
            stmt = stmt.where(
                after([organizations.c.name, organizations.c.id], [name, org_id], [False, False])
            )
        rows = (await self._session.execute(stmt)).all()
        page = [OrgWithRole(org, role) for org, role in rows[:limit]]
        if len(rows) <= limit:
            return page, ""
        last = page[-1].org
        return page, encode_cursor([last.name, str(last.id)])


def _parse_cursor(cursor: str) -> tuple[str, uuid.UUID]:
    values = decode_cursor(cursor)
    try:
        name, raw_id = values
        if not isinstance(name, str):
            raise ValueError("name")
        return name, uuid.UUID(raw_id)
    except (ValueError, TypeError, AttributeError) as exc:
        raise DomainValidationError("invalid_cursor", "Cursor is not valid.") from exc
