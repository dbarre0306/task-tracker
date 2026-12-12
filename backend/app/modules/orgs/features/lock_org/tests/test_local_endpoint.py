import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.orgs.features.lock_org.local_endpoint import lock_org
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.db import insert_organization

pytestmark = pytest.mark.db


async def test_locks_an_org_that_exists(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)

    assert await lock_org(UnitOfWork(db_session), org.id) is True


async def test_unknown_org_is_false(db_session: AsyncSession) -> None:
    assert await lock_org(UnitOfWork(db_session), uuid.uuid4()) is False
