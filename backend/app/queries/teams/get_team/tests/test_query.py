import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.queries.teams.get_team.model import TeamDetail
from app.queries.teams.get_team.query import SqlTeamDetailQuery
from tests.helpers.db import insert_team

pytestmark = pytest.mark.db


async def test_returns_the_teams_id_name_and_slug(db_session: AsyncSession) -> None:
    team = await insert_team(db_session, name="Acme", slug="acme")
    await insert_team(db_session, name="Other", slug="other")

    found = await SqlTeamDetailQuery(db_session).get(team.id)

    assert found == TeamDetail(team.id, "Acme", "acme")


async def test_an_unknown_team_is_none(db_session: AsyncSession) -> None:
    assert await SqlTeamDetailQuery(db_session).get(uuid.uuid4()) is None
