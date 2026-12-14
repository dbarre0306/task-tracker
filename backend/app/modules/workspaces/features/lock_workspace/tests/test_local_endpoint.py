import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.workspaces.features.lock_workspace.local_endpoint import lock_workspace
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.db import insert_workspace

pytestmark = pytest.mark.db


async def test_returns_the_locked_workspace(db_session: AsyncSession) -> None:
    workspace = await insert_workspace(db_session, "Blue Harbor")

    locked = await lock_workspace(UnitOfWork(db_session), workspace.id)

    assert locked is not None
    assert (locked.id, locked.name, locked.slug) == (workspace.id, "Blue Harbor", workspace.slug)


async def test_unknown_workspace_is_none(db_session: AsyncSession) -> None:
    assert await lock_workspace(UnitOfWork(db_session), uuid.uuid4()) is None
