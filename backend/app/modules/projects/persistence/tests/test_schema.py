import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.domain.project import Project
from app.modules.projects.persistence.repositories import SqlProjectRepository
from tests.helpers.db import insert_organization

pytestmark = pytest.mark.db


async def test_added_project_round_trips(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)

    await SqlProjectRepository(db_session).add(Project(org.id, "API", "Public API"))

    stored = (await db_session.execute(select(Project))).scalar_one()
    assert (stored.org_id, stored.key, stored.name) == (org.id, "API", "Public API")
    assert stored.created_at is not None
