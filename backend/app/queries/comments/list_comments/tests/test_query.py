import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.queries.comments.list_comments.model import Author
from app.queries.comments.list_comments.query import SqlCommentListQuery
from tests.helpers.db import (
    insert_comment,
    insert_organization,
    insert_project,
    insert_task,
    insert_user,
)

pytestmark = pytest.mark.db

T0 = datetime(2026, 12, 11, 9, 0, tzinfo=UTC)


async def _task(session: AsyncSession) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
    """A task, its reporter (who writes the comments) and its project."""
    user = await insert_user(session, full_name="Ada Lovelace")
    org = await insert_organization(session)
    project = await insert_project(session, org.id)
    task = await insert_task(session, project.id, user.id, 1)
    return task.id, user.id, project.id


async def _bodies(
    session: AsyncSession, task_id: uuid.UUID, limit: int = 20
) -> tuple[list[str], bool]:
    items, has_more = await SqlCommentListQuery(session).latest_for_task(task_id, limit)
    return [i.body for i in items], has_more


async def test_lists_the_tasks_comments_oldest_first_with_their_author(
    db_session: AsyncSession,
) -> None:
    task_id, ada, _ = await _task(db_session)
    await insert_comment(db_session, task_id, ada, "second", T0 + timedelta(minutes=1))
    await insert_comment(db_session, task_id, ada, "first", T0)

    items, has_more = await SqlCommentListQuery(db_session).latest_for_task(task_id, 20)

    assert [i.body for i in items] == ["first", "second"]
    assert items[0].author == Author(ada, "Ada Lovelace")
    assert items[0].created_at == T0
    assert has_more is False


async def test_a_limit_keeps_the_latest_and_says_older_ones_exist(
    db_session: AsyncSession,
) -> None:
    task_id, ada, _ = await _task(db_session)
    for n in range(5):
        await insert_comment(db_session, task_id, ada, f"c{n}", T0 + timedelta(minutes=n))

    assert await _bodies(db_session, task_id, limit=2) == (["c3", "c4"], True)
    assert await _bodies(db_session, task_id, limit=5) == (["c0", "c1", "c2", "c3", "c4"], False)


async def test_leaves_out_deleted_comments_and_other_tasks(db_session: AsyncSession) -> None:
    task_id, ada, project_id = await _task(db_session)
    other = await insert_task(db_session, project_id, ada, 2, title="Other")
    await insert_comment(db_session, task_id, ada, "kept", T0)
    await insert_comment(db_session, task_id, ada, "gone", T0, deleted_at=T0)
    await insert_comment(db_session, other.id, ada, "elsewhere", T0)

    assert await _bodies(db_session, task_id) == (["kept"], False)


async def test_comments_at_the_same_moment_keep_one_order(db_session: AsyncSession) -> None:
    task_id, ada, _ = await _task(db_session)
    for n in range(4):
        await insert_comment(db_session, task_id, ada, f"c{n}", T0)

    whole, _ = await _bodies(db_session, task_id)
    latest, _ = await _bodies(db_session, task_id, limit=2)

    assert latest == whole[-2:]
