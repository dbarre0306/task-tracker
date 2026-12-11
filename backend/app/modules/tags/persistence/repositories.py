import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tags.domain.tag import Tag
from app.modules.tags.persistence.tables import tags


class SqlTagRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, tag: Tag) -> None:
        self._session.add(tag)
        await self._session.flush()

    async def get(self, tag_id: uuid.UUID) -> Tag | None:
        stmt = select(Tag).where(tags.c.id == tag_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def save(self, tag: Tag) -> None:
        await self._session.flush()
