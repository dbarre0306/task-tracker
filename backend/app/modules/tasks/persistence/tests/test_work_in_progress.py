from datetime import UTC, datetime

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.domain.task import TaskStatus
from app.modules.tasks.persistence.repositories import SqlTaskRepository
from app.modules.tasks.persistence.tables import tasks
from tests.helpers.db import insert_organization, insert_project, insert_task, insert_user

pytestmark = pytest.mark.db

TODO, DOING, DONE = TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.DONE


async def test_counts_the_persons_live_tasks_in_progress_in_the_given_projects(
    db_session: AsyncSession,
) -> None:
    org = await insert_organization(db_session)
    ann, bob = await insert_user(db_session), await insert_user(db_session)
    api = await insert_project(db_session, org.id, key="API")
    web = await insert_project(db_session, org.id, key="WEB")
    elsewhere = await insert_project(db_session, org.id, key="OLD")
    await insert_task(db_session, api.id, ann.id, 1, status=DOING, assignee_id=ann.id)
    await insert_task(db_session, web.id, ann.id, 1, status=DOING, assignee_id=ann.id)
    await insert_task(db_session, api.id, ann.id, 2, status=TODO, assignee_id=ann.id)
    await insert_task(db_session, api.id, ann.id, 3, status=DONE, assignee_id=ann.id)
    await insert_task(db_session, api.id, ann.id, 4, status=DOING, assignee_id=bob.id)
    await insert_task(db_session, api.id, ann.id, 5, status=DOING)
    await insert_task(db_session, elsewhere.id, ann.id, 1, status=DOING, assignee_id=ann.id)
    gone = await insert_task(db_session, api.id, ann.id, 6, status=DOING, assignee_id=ann.id)
    gone.deleted_at = datetime.now(UTC)
    await db_session.flush()
    repo = SqlTaskRepository(db_session)

    assert await repo.count_in_progress(ann.id, [api.id, web.id]) == 2
    assert await repo.count_in_progress(bob.id, [api.id, web.id]) == 1
    assert await repo.count_in_progress(ann.id, []) == 0


async def test_reload_reads_what_was_committed_since(db_session: AsyncSession) -> None:
    org = await insert_organization(db_session)
    ann = await insert_user(db_session)
    api = await insert_project(db_session, org.id)
    task = await insert_task(db_session, api.id, ann.id, 1)
    repo = SqlTaskRepository(db_session)
    # Behind the ORM's back, as another transaction's committed write would be.
    await db_session.execute(update(tasks).where(tasks.c.id == task.id).values(status=DOING.value))

    reloaded = await repo.reload(task.id)

    assert reloaded is task
    assert task.status == DOING
