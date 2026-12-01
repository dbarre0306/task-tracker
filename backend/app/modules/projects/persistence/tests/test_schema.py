import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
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


async def test_duplicate_key_in_an_org_violates_uq_projects_org_id_key(
    db_session: AsyncSession,
) -> None:
    org = await insert_organization(db_session)
    repository = SqlProjectRepository(db_session)
    await repository.add(Project(org.id, "API", "Public API"))

    with pytest.raises(IntegrityError, match="uq_projects_org_id_key"):
        await repository.add(Project(org.id, "API", "Other"))


async def test_same_key_in_different_orgs_is_allowed(db_session: AsyncSession) -> None:
    repository = SqlProjectRepository(db_session)
    await repository.add(Project((await insert_organization(db_session)).id, "API", "A"))

    await repository.add(Project((await insert_organization(db_session)).id, "API", "B"))


async def test_get_finds_a_project_by_id_and_none_for_an_unknown_id(
    db_session: AsyncSession,
) -> None:
    org = await insert_organization(db_session)
    repository = SqlProjectRepository(db_session)
    project = Project(org.id, "API", "Public API")
    await repository.add(project)

    assert await repository.get(project.id) is project
    assert await repository.get(uuid.uuid4()) is None
