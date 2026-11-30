import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.orgs.persistence.repositories import (
    SqlMembershipRepository,
    SqlOrganizationRepository,
)
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership, insert_organization, insert_user
from tests.helpers.factories import make_membership, make_organization

pytestmark = pytest.mark.db


async def test_organization_add_then_get(db_session: AsyncSession) -> None:
    repo = SqlOrganizationRepository(db_session)
    org = make_organization(name="Acme", slug="acme")

    repo.add(org)
    await db_session.flush()
    db_session.expunge(org)

    stored = await repo.get(org.id)
    assert stored is not None
    assert (stored.name, stored.slug) == ("Acme", "acme")


async def test_organization_get_unknown_is_none(db_session: AsyncSession) -> None:
    assert await SqlOrganizationRepository(db_session).get(uuid.uuid4()) is None


async def test_membership_add_then_get(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    org = await insert_organization(db_session)
    repo = SqlMembershipRepository(db_session)
    membership = make_membership(user.id, org.id, Role.MEMBER)

    repo.add(membership)
    await db_session.flush()
    db_session.expunge(membership)

    stored = await repo.get(user.id, org.id)
    assert stored is not None
    assert stored.role is Role.MEMBER


async def test_membership_get_is_scoped_to_user_and_org(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    other = await insert_user(db_session)
    org = await insert_organization(db_session)
    other_org = await insert_organization(db_session)
    await insert_membership(db_session, user.id, org.id)
    repo = SqlMembershipRepository(db_session)

    assert await repo.get(other.id, org.id) is None
    assert await repo.get(user.id, other_org.id) is None
    assert await repo.get(user.id, org.id) is not None
