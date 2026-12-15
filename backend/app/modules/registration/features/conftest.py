from collections.abc import AsyncIterator

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker
from tests.helpers.factories import TEST_WORKSPACE_ID

_NEW_TEAMS = "SELECT id FROM teams WHERE workspace_id <> :test"
_NEW_PROJECTS = f"SELECT id FROM projects WHERE team_id IN ({_NEW_TEAMS})"
_NEW_USERS = "SELECT id FROM users WHERE workspace_id <> :test"

# Children first, so no foreign key is left dangling.
_PURGE = [
    f"DELETE FROM tasks WHERE project_id IN ({_NEW_PROJECTS})",
    f"DELETE FROM projects WHERE team_id IN ({_NEW_TEAMS})",
    f"DELETE FROM tags WHERE team_id IN ({_NEW_TEAMS})",
    f"DELETE FROM audit_log WHERE team_id IN ({_NEW_TEAMS})",
    f"DELETE FROM memberships WHERE team_id IN ({_NEW_TEAMS})",
    "DELETE FROM teams WHERE workspace_id <> :test",
    f"DELETE FROM refresh_tokens WHERE user_id IN ({_NEW_USERS})",
    f"DELETE FROM password_credentials WHERE user_id IN ({_NEW_USERS})",
    "DELETE FROM users WHERE workspace_id <> :test",
    "DELETE FROM workspaces WHERE id <> :test",
]


@pytest.fixture
async def purge_workspaces(db_client: AsyncClient) -> AsyncIterator[None]:
    """Sign-ups commit a whole sample workspace; other DB tests expect its tables empty."""
    yield
    async with get_sessionmaker()() as session:
        for statement in _PURGE:
            await session.execute(text(statement), {"test": TEST_WORKSPACE_ID})
        await commit_session(session)
