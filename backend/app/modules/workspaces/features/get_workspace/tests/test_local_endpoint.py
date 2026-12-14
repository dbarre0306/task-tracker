import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.workspaces.features.get_workspace.local_endpoint import get_workspace
from app.persistence.unit_of_work import UnitOfWork
from tests.helpers.db import insert_workspace

pytestmark = pytest.mark.db


async def test_returns_the_workspace(db_session: AsyncSession) -> None:
    workspace = await insert_workspace(db_session, "Blue Harbor")

    found = await get_workspace(UnitOfWork(db_session), workspace.id)

    assert found is not None
    assert (found.id, found.name, found.slug) == (workspace.id, "Blue Harbor", workspace.slug)


async def test_unknown_workspace_is_none(db_session: AsyncSession) -> None:
    assert await get_workspace(UnitOfWork(db_session), uuid.uuid4()) is None
