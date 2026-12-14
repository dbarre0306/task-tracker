"""Read side of a workspace's people: its users, each with the orgs they are in."""

import uuid
from collections import defaultdict

from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.orgs.persistence.tables import memberships, organizations
from app.modules.users.persistence.tables import users
from app.queries.users.list_people.model import Person, PersonOrg


def in_workspace_of(user_id: uuid.UUID) -> ColumnElement[bool]:
    """The user belongs to the same workspace as `user_id`."""
    workspace = select(users.c.workspace_id).where(users.c.id == user_id).scalar_subquery()
    return users.c.workspace_id == workspace


def matches_text(text: str) -> ColumnElement[bool]:
    """The name or email holds `text`, ignoring case; `%` and `_` match literally."""
    return or_(
        *(column.icontains(text, autoescape=True) for column in (users.c.full_name, users.c.email))
    )


def filter_conditions(user_id: uuid.UUID, text: str) -> list[ColumnElement[bool]]:
    """Active people of the workspace, narrowed by `text` when there is one."""
    conditions = [in_workspace_of(user_id), users.c.is_active.is_(True)]
    if text:
        conditions.append(matches_text(text))
    return conditions


def counted_toward_cap(user_id: uuid.UUID) -> list[ColumnElement[bool]]:
    """Every person of the workspace, inactive ones included, as the people cap counts them."""
    return [in_workspace_of(user_id)]


class SqlPeopleQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_for_workspace_of(
        self, user_id: uuid.UUID, *, text: str, limit: int
    ) -> tuple[list[Person], bool]:
        # None of `users`, `memberships` or `organizations` has `deleted_at`.
        stmt = (
            select(users.c.id, users.c.email, users.c.full_name)
            .where(*filter_conditions(user_id, text))
            # Emails are unique, so ending on the email makes the order total.
            .order_by(func.lower(users.c.full_name), users.c.email)
            .limit(limit + 1)
        )
        rows = (await self._session.execute(stmt)).all()
        page = rows[:limit]
        orgs = await self._orgs_of([row.id for row in page])
        people = [Person(row.id, row.email, row.full_name, orgs[row.id]) for row in page]
        return people, len(rows) > limit

    async def count_workspace_of(self, user_id: uuid.UUID) -> int:
        stmt = select(func.count()).select_from(users).where(*counted_toward_cap(user_id))
        return (await self._session.execute(stmt)).scalar_one()

    async def _orgs_of(self, user_ids: list[uuid.UUID]) -> dict[uuid.UUID, list[PersonOrg]]:
        """Each user's orgs, by name: one statement for the whole page."""
        stmt = (
            select(
                memberships.c.user_id,
                organizations.c.id,
                organizations.c.name,
                organizations.c.slug,
                memberships.c.role,
            )
            .select_from(
                memberships.join(organizations, organizations.c.id == memberships.c.org_id)
            )
            .where(memberships.c.user_id.in_(user_ids))
            .order_by(func.lower(organizations.c.name), organizations.c.id)
        )
        result: dict[uuid.UUID, list[PersonOrg]] = defaultdict(list)
        for row in (await self._session.execute(stmt)).all():
            result[row.user_id].append(PersonOrg(row.id, row.name, row.slug, row.role))
        return result
