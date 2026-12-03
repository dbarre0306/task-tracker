"""Shared seeding logic: test accounts and the "Test" org in the DATABASE_URL database.

Calls the real slice handlers, so passwords are hashed and audit entries are written exactly
as in the app. Safe to re-run: existing users, the org and its memberships are left alone.
"""

import sys
import uuid
from collections.abc import Awaitable, Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select  # noqa: E402

from app.bootstrap import start_mappers  # noqa: E402
from app.modules.orgs.features.add_member import handler as add_member  # noqa: E402
from app.modules.orgs.features.add_member.unit_of_work import AddMemberUnitOfWork  # noqa: E402
from app.modules.orgs.features.create_org import handler as create_org  # noqa: E402
from app.modules.orgs.features.create_org.unit_of_work import CreateOrgUnitOfWork  # noqa: E402
from app.modules.orgs.persistence.tables import organizations  # noqa: E402
from app.modules.registration.features.register import handler as register  # noqa: E402
from app.modules.registration.features.register.unit_of_work import RegisterUnitOfWork  # noqa: E402
from app.modules.users.features.get_user_by_email.local_endpoint import UserDTO  # noqa: E402
from app.persistence.session import dispose_engine, get_sessionmaker  # noqa: E402
from app.shared.actor import Actor  # noqa: E402
from app.shared.domain.permissions import Role  # noqa: E402

PASSWORD = "xxxxxxxx"
ORG_NAME = "Test"
ORG_SLUG = "test"
OWNER_EMAIL = "owner@test.com"

# (email, role in the Test org or None for no membership)
ACCOUNTS: list[tuple[str, Role | None]] = [
    (OWNER_EMAIL, Role.OWNER),
    ("contributor@test.com", Role.CONTRIBUTOR),
    ("viewer@test.com", Role.VIEWER),
    ("contributor2@test.com", None),
    ("viewer2@test.com", None),
]


def full_name_for(email: str) -> str:
    return email.split("@")[0].capitalize()


async def ensure_user(email: str, full_name: str | None = None) -> UserDTO:
    """Register the account, or return the existing one."""
    async with get_sessionmaker()() as session:
        uow = RegisterUnitOfWork(session)
        existing = await uow.get_user_by_email(email)
        if existing is not None:
            return existing
        user = await register.handle(
            register.Register(email, PASSWORD, full_name or full_name_for(email)), uow
        )
        await session.commit()
        return user


async def ensure_org(owner: UserDTO, name: str = ORG_NAME, slug: str = ORG_SLUG) -> uuid.UUID:
    """Create the org owned by `owner`, unless one with this slug exists; return its id."""
    async with get_sessionmaker()() as session:
        existing = await session.scalar(
            select(organizations.c.id).where(organizations.c.slug == slug)
        )
        if existing is not None:
            return existing
        uow = CreateOrgUnitOfWork(session)
        created = await create_org.handle(create_org.CreateOrg(name, slug), Actor(owner.id), uow)
        await session.commit()
        return created.org.id


async def ensure_member(owner: UserDTO, org_id: uuid.UUID, email: str, role: Role) -> None:
    async with get_sessionmaker()() as session:
        uow = AddMemberUnitOfWork(session)
        user = await uow.get_user_by_email(email)
        assert user is not None
        if await uow.memberships.get(user.id, org_id) is not None:
            return
        await add_member.handle(add_member.AddMember(org_id, email, role), Actor(owner.id), uow)
        await session.commit()


async def seed() -> None:
    users = {email: await ensure_user(email) for email, _ in ACCOUNTS}
    owner = users[OWNER_EMAIL]
    org_id = await ensure_org(owner)

    for email, role in ACCOUNTS:
        if role is not None and role is not Role.OWNER:
            await ensure_member(owner, org_id, email, role)
    print(f"Seeded {len(ACCOUNTS)} accounts and org '{ORG_NAME}'.")


async def run(label: str, extra: Callable[[], Awaitable[None]] | None = None) -> None:
    """Seed the database named by DATABASE_URL; `label` only names it in the output.

    `extra`, if given, runs after the base seed (e.g. the demo data seeded into prod only).
    """
    start_mappers()
    try:
        await seed()
        if extra is not None:
            await extra()
        print(f"({label} database)")
    finally:
        await dispose_engine()
