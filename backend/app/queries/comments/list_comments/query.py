"""Read side of a task's comment thread, each comment joined to its author.

Core selects bypass the ORM soft-delete listener, so `comments.deleted_at` is filtered by hand.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.comments.persistence.tables import comments
from app.modules.users.persistence.tables import users
from app.queries.comments.list_comments.model import Author, CommentItem


class SqlCommentListQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def latest_for_task(
        self, task_id: uuid.UUID, limit: int
    ) -> tuple[list[CommentItem], bool]:
        stmt = (
            select(
                comments.c.id,
                comments.c.task_id,
                comments.c.author_id,
                users.c.full_name,
                comments.c.body,
                comments.c.created_at,
            )
            .join(users, users.c.id == comments.c.author_id)
            .where(comments.c.task_id == task_id, comments.c.deleted_at.is_(None))
            # Newest first to cut at `limit`; one more row tells whether older ones exist.
            .order_by(comments.c.created_at.desc(), comments.c.id.desc())
            .limit(limit + 1)
        )
        rows = (await self._session.execute(stmt)).all()
        latest = [
            CommentItem(r.id, r.task_id, Author(r.author_id, r.full_name), r.body, r.created_at)
            for r in rows[:limit]
        ]
        return latest[::-1], len(rows) > limit
