from collections.abc import AsyncIterator

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.persistence.session import commit_session, get_sessionmaker
from tests.helpers.factories import TEST_WORKSPACE_ID

_NEW_ORGS = "SELECT id FROM organizations WHERE workspace_id <> :test"
_NEW_PROJECTS = f"SELECT id FROM projects WHERE org_id IN ({_NEW_ORGS})"
_NEW_USERS = "SELECT id FROM users WHERE workspace_id <> :test"

# Children first, so no foreign key is left dangling.
_PURGE = [
    f"DELETE FROM tasks WHERE project_id IN ({_NEW_PROJECTS})",
    f"DELETE FROM projects WHERE org_id IN ({_NEW_ORGS})",
    f"DELETE FROM audit_log WHERE org_id IN ({_NEW_ORGS})",
    f"DELETE FROM memberships WHERE org_id IN ({_NEW_ORGS})",
    "DELETE FROM organizations WHERE workspace_id <> :test",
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
