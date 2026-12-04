from datetime import UTC, datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.features.list_project_ids.local_endpoint import list_project_ids
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.db import insert_organization, insert_project

pytestmark = pytest.mark.db


async def test_lists_the_orgs_live_projects_only(db_session: AsyncSession) -> None:
    org, other_org = await insert_organization(db_session), await insert_organization(db_session)
    api = await insert_project(db_session, org.id, key="API")
    web = await insert_project(db_session, org.id, key="WEB")
    deleted = await insert_project(db_session, org.id, key="OLD")
    deleted.deleted_at = datetime.now(UTC)
    await insert_project(db_session, other_org.id, key="API")
    await db_session.flush()

    ids = await list_project_ids(UnitOfWork(db_session), org.id)

    assert sorted(ids) == sorted([api.id, web.id])
