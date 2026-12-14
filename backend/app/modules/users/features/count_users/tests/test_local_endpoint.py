import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.features.count_users.local_endpoint import count_users
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.db import insert_user, insert_workspace

pytestmark = pytest.mark.db


async def test_counts_the_workspaces_users_inactive_ones_included(
    db_session: AsyncSession,
) -> None:
    workspace = await insert_workspace(db_session)
    other = await insert_workspace(db_session)
    await insert_user(db_session, workspace_id=workspace.id)
    await insert_user(db_session, workspace_id=workspace.id, is_active=False)
    await insert_user(db_session, workspace_id=other.id)

    assert await count_users(UnitOfWork(db_session), workspace.id) == 2
