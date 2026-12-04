import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.features.lock_project.local_endpoint import lock_project
from app.persistence.unit_of_work import UnitOfWork
from app.shared.domain.errors import NotFound
from tests.helpers.db import insert_organization, insert_project

pytestmark = pytest.mark.db


async def test_locks_a_live_project_and_refuses_a_deleted_or_unknown_one(
    db_session: AsyncSession,
) -> None:
    org = await insert_organization(db_session)
    live = await insert_project(db_session, org.id, key="API")
    deleted = await insert_project(db_session, org.id, key="WEB")
    deleted.deleted_at = datetime.now(UTC)
    await db_session.flush()
    uow = UnitOfWork(db_session)

    await lock_project(uow, live.id)
    with pytest.raises(NotFound):
        await lock_project(uow, deleted.id)
    with pytest.raises(NotFound):
        await lock_project(uow, uuid.uuid4())
