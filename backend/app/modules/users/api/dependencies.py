import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.api.protocol import UsersApi
from app.modules.users.api.types import UserInfo
from app.modules.users.domain.user import User
from app.modules.users.persistence.repository import SqlUserRepository
from app.persistence.session import SessionDep


def _info(user: User) -> UserInfo:
    return UserInfo(
        id=user.id, email=user.email, full_name=user.full_name, is_active=user.is_active
    )


class SqlUsersApi:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._users = SqlUserRepository(session)

    async def get(self, user_id: uuid.UUID) -> UserInfo | None:
        user = await self._users.get(user_id)
        return _info(user) if user is not None else None

    async def get_by_email(self, email: str) -> UserInfo | None:
        user = await self._users.get_by_email(email)
        return _info(user) if user is not None else None

    async def create(self, email: str, full_name: str) -> UserInfo:
        user = User(email=email, full_name=full_name)
        self._users.add(user)
        await self._session.flush()
        return _info(user)


def get_users_api(session: SessionDep) -> UsersApi:
    return SqlUsersApi(session)
