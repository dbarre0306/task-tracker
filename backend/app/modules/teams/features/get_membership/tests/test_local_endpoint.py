import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.teams.features.get_membership.local_endpoint import MembershipDTO, get_membership
from app.persistence.unit_of_work import UnitOfWork
from app.shared.domain.permissions import Role
from tests.helpers.db import insert_membership, insert_team, insert_user

pytestmark = pytest.mark.db


async def test_returns_a_dto(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    team = await insert_team(db_session)
    await insert_membership(db_session, user.id, team.id, Role.VIEWER)

    found = await get_membership(UnitOfWork(db_session), user.id, team.id)

    assert found == MembershipDTO(user_id=user.id, team_id=team.id, role=Role.VIEWER, wip_limit=3)


async def test_non_member_returns_none(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    team = await insert_team(db_session)

    assert await get_membership(UnitOfWork(db_session), user.id, team.id) is None
    assert await get_membership(UnitOfWork(db_session), user.id, uuid.uuid4()) is None
