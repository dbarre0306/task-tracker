import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.api.protocol import UsersApi
from app.modules.users.api.types import UserInfo
from app.modules.users.domain.user import User
from app.modules.users.features.create_user.handler import CreateUser, CreateUserHandler
from app.modules.users.features.get_user.handler import GetUser, GetUserHandler
from app.modules.users.features.get_user_by_email.handler import (
    GetUserByEmail,
    GetUserByEmailHandler,
)
from app.modules.users.persistence.unit_of_work import UsersSqlUnitOfWork
from app.persistence.session import SessionDep


def _info(user: User) -> UserInfo:
    return UserInfo(
        id=user.id, email=user.email, full_name=user.full_name, is_active=user.is_active
    )


class SqlUsersApi:
    """Thin facade over the users use cases, running them in the request's session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        uow = UsersSqlUnitOfWork(session)
        self._get_user = GetUserHandler(uow)
        self._get_user_by_email = GetUserByEmailHandler(uow)
        self._create_user = CreateUserHandler(uow)

    async def get(self, user_id: uuid.UUID) -> UserInfo | None:
        user = await self._get_user.handle(GetUser(user_id))
        return _info(user) if user is not None else None

    async def get_by_email(self, email: str) -> UserInfo | None:
        user = await self._get_user_by_email.handle(GetUserByEmail(email))
        return _info(user) if user is not None else None

    async def create(self, email: str, full_name: str) -> UserInfo:
        user = await self._create_user.handle(CreateUser(email, full_name))
        await self._session.flush()
        return _info(user)


def get_users_api(session: SessionDep) -> UsersApi:
    return SqlUsersApi(session)
