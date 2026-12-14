import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tags.features.find_tags.local_endpoint import TagDTO, find_tags
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.db import insert_tag, insert_team

pytestmark = pytest.mark.db


async def test_finds_the_teams_tags_among_the_ids_active_or_not(db_session: AsyncSession) -> None:
    team = await insert_team(db_session)
    other = await insert_team(db_session)
    bug = await insert_tag(db_session, team.id, "Bug")
    old = await insert_tag(db_session, team.id, "Old", is_active=False)
    foreign = await insert_tag(db_session, other.id, "Bug")
    await insert_tag(db_session, team.id, "Not asked for")

    found = await find_tags(
        UnitOfWork(db_session), team.id, [bug.id, old.id, foreign.id, uuid.uuid4()]
    )

    assert sorted(found, key=lambda t: t.name) == [
        TagDTO(id=bug.id, team_id=team.id, name="Bug", is_active=True),
        TagDTO(id=old.id, team_id=team.id, name="Old", is_active=False),
    ]


async def test_no_ids_find_nothing(db_session: AsyncSession) -> None:
    team = await insert_team(db_session)
    await insert_tag(db_session, team.id)

    assert await find_tags(UnitOfWork(db_session), team.id, []) == []
