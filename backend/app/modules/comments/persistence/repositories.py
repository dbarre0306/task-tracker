import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.comments.domain.comment import Comment
from app.modules.comments.persistence.tables import comments


class SqlCommentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, comment: Comment) -> None:
        self._session.add(comment)
        await self._session.flush()

    async def get(self, comment_id: uuid.UUID) -> Comment | None:
        stmt = select(Comment).where(comments.c.id == comment_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()
