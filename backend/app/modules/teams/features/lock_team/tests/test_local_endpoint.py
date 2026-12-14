import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.teams.features.lock_team.local_endpoint import lock_team
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.db import insert_team

pytestmark = pytest.mark.db


async def test_locks_a_team_that_exists(db_session: AsyncSession) -> None:
    team = await insert_team(db_session)

    assert await lock_team(UnitOfWork(db_session), team.id) is True


async def test_unknown_team_is_false(db_session: AsyncSession) -> None:
    assert await lock_team(UnitOfWork(db_session), uuid.uuid4()) is False
