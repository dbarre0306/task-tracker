import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.persistence.tables import projects
from app.queries.projects.get_project.model import ProjectDetail
from app.queries.projects.get_project.query import SqlProjectDetailQuery
from tests.helpers.db import insert_project, insert_team

pytestmark = pytest.mark.db


async def test_returns_the_teams_project_with_that_key(db_session: AsyncSession) -> None:
    team = await insert_team(db_session)
    api = await insert_project(db_session, team.id, "API", "Public API")
    await insert_project(db_session, team.id, "WEB", "Web")

    found = await SqlProjectDetailQuery(db_session).get_by_key(team.id, "API")

    assert found == ProjectDetail(api.id, team.id, "API", "Public API")


async def test_an_unknown_key_is_none(db_session: AsyncSession) -> None:
    team = await insert_team(db_session)

    assert await SqlProjectDetailQuery(db_session).get_by_key(team.id, "API") is None


async def test_the_same_key_in_another_team_is_not_found(db_session: AsyncSession) -> None:
    team = await insert_team(db_session)
    other = await insert_team(db_session)
    await insert_project(db_session, other.id, "API", "Elsewhere")

    assert await SqlProjectDetailQuery(db_session).get_by_key(team.id, "API") is None
    assert await SqlProjectDetailQuery(db_session).get_by_key(uuid.uuid4(), "API") is None


async def test_a_deleted_project_is_none(db_session: AsyncSession) -> None:
    """A Core select skips the ORM soft-delete listener, so the query must filter by hand."""
    team = await insert_team(db_session)
    project = await insert_project(db_session, team.id, "API", "Public API")
    await db_session.execute(
        update(projects).where(projects.c.id == project.id).values(deleted_at=datetime.now(UTC))
    )

    assert await SqlProjectDetailQuery(db_session).get_by_key(team.id, "API") is None
