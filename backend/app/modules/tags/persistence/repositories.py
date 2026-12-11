from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tags.domain.tag import Tag


class SqlTagRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, tag: Tag) -> None:
        self._session.add(tag)
        await self._session.flush()
