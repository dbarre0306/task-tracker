import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.domain.user import User
from app.modules.users.persistence.tables import users


class SqlUserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, user_id: uuid.UUID) -> User | None:
        return await self._session.get(User, user_id)

    async def get_many(self, user_ids: list[uuid.UUID]) -> list[User]:
        result = await self._session.execute(select(User).where(users.c.id.in_(user_ids)))
        return list(result.scalars())

    async def get_by_email(self, email: str) -> User | None:
        result = await self._session.execute(select(User).where(users.c.email == email))
        return result.scalar_one_or_none()

    def add(self, user: User) -> None:
        self._session.add(user)

    async def count_in_workspace(self, workspace_id: uuid.UUID) -> int:
        stmt = select(func.count()).select_from(users).where(users.c.workspace_id == workspace_id)
        return (await self._session.execute(stmt)).scalar_one()
