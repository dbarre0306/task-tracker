"""Test-only database helpers that may reach into any module's entities."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.persistence.unit_of_work import AuthSqlUnitOfWork
from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.organization import Organization
from app.modules.users.api.dependencies import SqlUsersApi
from app.modules.users.domain.user import User
from app.modules.webhooks.domain.webhook import Webhook
from app.shared.domain.permissions import Role
from tests.helpers.factories import make_membership, make_organization, make_user


async def insert_user(session: AsyncSession, email: str | None = None, **overrides: object) -> User:
    """Add a user and flush it so rows that reference it can follow."""
    user = make_user(email, **overrides)
    session.add(user)
    await session.flush()
    return user


def auth_uow(session: AsyncSession) -> AuthSqlUnitOfWork:
    """An auth unit of work wired like the app wires it (users through the users api)."""
    return AuthSqlUnitOfWork(session, SqlUsersApi(session))


async def insert_organization(session: AsyncSession, **overrides: object) -> Organization:
    org = make_organization(**overrides)
    session.add(org)
    await session.flush()
    return org


async def insert_membership(
    session: AsyncSession, user_id: uuid.UUID, org_id: uuid.UUID, role: Role = Role.OWNER
) -> Membership:
    membership = make_membership(user_id, org_id, role)
    session.add(membership)
    await session.flush()
    return membership


async def insert_webhook(
    session: AsyncSession, org_id: uuid.UUID, events: list[str], is_active: bool = True
) -> Webhook:
    hook = Webhook(org_id, "https://example.test/hook", "s3cret", events, is_active)
    session.add(hook)
    await session.flush()
    return hook
