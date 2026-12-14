import asyncio
import os

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import get_settings
from app.modules.audit.persistence import tables as _audit_tables  # noqa: F401  (registers tables)
from app.modules.auth.persistence import tables as _auth_tables  # noqa: F401  (registers tables)
from app.modules.comments.persistence import (  # noqa: F401  (registers tables)
    tables as _comments_tables,
)
from app.modules.projects.persistence import (  # noqa: F401  (registers tables)
    tables as _projects_tables,
)
from app.modules.tags.persistence import tables as _tags_tables  # noqa: F401  (registers tables)
from app.modules.tasks.persistence import tables as _tasks_tables  # noqa: F401  (registers tables)
from app.modules.teams.persistence import tables as _teams_tables  # noqa: F401  (registers tables)
from app.modules.users.persistence import tables as _users_tables  # noqa: F401  (registers tables)
from app.modules.webhooks.persistence import (  # noqa: F401  (registers tables)
    tables as _webhooks_tables,
)
from app.modules.workspaces.persistence import (  # noqa: F401  (registers tables)
    tables as _workspaces_tables,
)
from app.persistence.metadata import metadata

config = context.config
target_metadata = metadata


def _url() -> str:
    # ALEMBIC_DATABASE_URL lets the test harness migrate the test DB.
    return os.environ.get("ALEMBIC_DATABASE_URL") or get_settings().database_url


def run_migrations_offline() -> None:
    context.configure(url=_url(), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def _do_run(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    engine = create_async_engine(_url(), poolclass=pool.NullPool)
    async with engine.connect() as connection:
        await connection.run_sync(_do_run)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
