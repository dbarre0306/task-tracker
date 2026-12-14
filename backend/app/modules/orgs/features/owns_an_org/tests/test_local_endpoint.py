import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.orgs.features.owns_an_org.local_endpoint import owns_an_org
from app.persistence.unit_of_work import UnitOfWork
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership, insert_organization, insert_user

pytestmark = pytest.mark.db


async def test_an_owner_of_one_org_owns_an_org(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    viewing = await insert_organization(db_session)
    owning = await insert_organization(db_session)
    await insert_membership(db_session, user.id, viewing.id, Role.VIEWER)
    await insert_membership(db_session, user.id, owning.id, Role.OWNER)

    assert await owns_an_org(UnitOfWork(db_session), user.id) is True


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_other_roles_do_not(db_session: AsyncSession, role: Role) -> None:
    user = await insert_user(db_session)
    org = await insert_organization(db_session)
    await insert_membership(db_session, user.id, org.id, role)

    assert await owns_an_org(UnitOfWork(db_session), user.id) is False


async def test_someone_in_no_org_does_not(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)

    assert await owns_an_org(UnitOfWork(db_session), user.id) is False
