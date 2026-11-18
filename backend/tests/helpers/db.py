"""Test-only database helpers that may reach into any module's entities."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.persistence.unit_of_work import AuthSqlUnitOfWork
from app.modules.users.api.dependencies import SqlUsersApi
from app.modules.users.domain.user import User
from tests.helpers.factories import make_user


async def insert_user(session: AsyncSession, email: str | None = None, **overrides: object) -> User:
    """Add a user and flush it so rows that reference it can follow."""
    user = make_user(email, **overrides)
    session.add(user)
    await session.flush()
    return user


def auth_uow(session: AsyncSession) -> AuthSqlUnitOfWork:
    """An auth unit of work wired like the app wires it (users through the users api)."""
    return AuthSqlUnitOfWork(session, SqlUsersApi(session))
