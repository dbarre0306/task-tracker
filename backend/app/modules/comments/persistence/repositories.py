from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.comments.domain.comment import Comment


class SqlCommentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, comment: Comment) -> None:
        self._session.add(comment)
        await self._session.flush()
