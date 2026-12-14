import uuid

import pytest

from app.modules.users.domain.user import User
from app.modules.users.features.me.handler import Me, handle
from app.modules.users.features.me.unit_of_work import MeUnitOfWork
from app.modules.workspaces.features.get_workspace.local_endpoint import WorkspaceDTO
from app.shared.actor import Actor
from app.shared.domain.errors import AuthError
from tests.helpers.uow import fake_uow

USER_ID = uuid.uuid4()
WORKSPACE = WorkspaceDTO(id=uuid.uuid4(), name="Blue Harbor", slug="blueharbor")


class FakeUsers:
    def __init__(self, *users: User) -> None:
        self.items = {u.id: u for u in users}

    async def get(self, user_id: uuid.UUID) -> User | None:
        return self.items.get(user_id)


def FakeUoW(*users: User, workspace: WorkspaceDTO | None = WORKSPACE) -> MeUnitOfWork:  # noqa: N802
    async def get_workspace(workspace_id: uuid.UUID) -> WorkspaceDTO | None:
        return workspace if workspace is not None and workspace_id == workspace.id else None

    return fake_uow(MeUnitOfWork, users=FakeUsers(*users), get_workspace=get_workspace)


def _user(is_active: bool = True) -> User:
    return User(
        email="a@example.com",
        full_name="A",
        workspace_id=WORKSPACE.id,
        is_active=is_active,
        id=USER_ID,
    )


async def test_returns_the_user_and_their_workspace() -> None:
    user = _user()
    assert await handle(Actor(USER_ID), FakeUoW(user)) == Me(user, WORKSPACE)


async def test_missing_workspace() -> None:
    with pytest.raises(AuthError) as ei:
        await handle(Actor(USER_ID), FakeUoW(_user(), workspace=None))
    assert ei.value.code == "invalid_auth"


async def test_missing_user() -> None:
    with pytest.raises(AuthError) as ei:
        await handle(Actor(USER_ID), FakeUoW())
    assert ei.value.code == "invalid_auth"


async def test_inactive_user() -> None:
    with pytest.raises(AuthError) as ei:
        await handle(Actor(USER_ID), FakeUoW(_user(is_active=False)))
    assert ei.value.code == "invalid_auth"
