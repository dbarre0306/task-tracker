"""Demo data for manual frontend testing, seeded into prod only (`make seed`).

Signs up a demo visitor exactly as the register page does, so their workspace gets the sample
orgs (Aurora Orbital and Fernwood Coffee Roasters) with fictional colleagues and tasks. Safe to
re-run: an existing demo workspace is left alone.
"""

from datetime import UTC, datetime

from seed_lib import PASSWORD

from app.modules.registration.features.register import handler as register
from app.modules.registration.features.register.unit_of_work import RegisterUnitOfWork
from app.persistence.session import get_sessionmaker
from app.shared.domain.errors import DomainValidationError

FULL_NAME = "Alex Morgan"
WORKSPACE = "Demo"


async def seed_demo() -> None:
    async with get_sessionmaker()() as session:
        cmd = register.Register(FULL_NAME, WORKSPACE, PASSWORD)
        try:
            user = await register.handle(cmd, RegisterUnitOfWork(session), datetime.now(UTC))
        except DomainValidationError as exc:
            if exc.code != "workspace_taken":
                raise
            print(f"Demo workspace '{WORKSPACE}' already exists.")
            return
        await session.commit()
    print(f"Seeded demo workspace '{WORKSPACE}': sign in as {user.email} / {PASSWORD}.")
