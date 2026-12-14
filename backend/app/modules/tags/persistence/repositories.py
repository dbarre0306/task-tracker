import uuid
from collections.abc import Collection

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tags.domain.tag import Tag
from app.modules.tags.persistence.tables import tags


class SqlTagRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, tag: Tag) -> None:
        self._session.add(tag)
        await self._session.flush()

    async def count_in_team(self, team_id: uuid.UUID) -> int:
        stmt = select(func.count()).select_from(tags).where(tags.c.team_id == team_id)
        return (await self._session.execute(stmt)).scalar_one()

    async def get(self, tag_id: uuid.UUID) -> Tag | None:
        stmt = select(Tag).where(tags.c.id == tag_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def save(self, tag: Tag) -> None:
        await self._session.flush()

    async def remove(self, tag: Tag) -> None:
        await self._session.delete(tag)
        await self._session.flush()

    async def in_team(self, team_id: uuid.UUID, tag_ids: Collection[uuid.UUID]) -> list[Tag]:
        if not tag_ids:
            return []
        stmt = (
            select(Tag)
            .where(tags.c.team_id == team_id, tags.c.id.in_(tag_ids))
            .with_for_update(read=True)
        )
        return list((await self._session.execute(stmt)).scalars())
