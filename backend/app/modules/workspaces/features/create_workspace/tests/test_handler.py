import pytest

from app.modules.workspaces.domain.workspace import Workspace
from app.modules.workspaces.features.create_workspace.handler import CreateWorkspace, handle
from app.modules.workspaces.features.create_workspace.unit_of_work import CreateWorkspaceUnitOfWork
from app.shared.domain.errors import DomainValidationError
from tests.helpers.uow import fake_uow


class FakeWorkspaces:
    def __init__(self) -> None:
        self.added: list[Workspace] = []

    async def get_by_slug(self, slug: str) -> Workspace | None:
        return next((w for w in self.added if w.slug == slug), None)

    async def add(self, workspace: Workspace) -> None:
        self.added.append(workspace)


async def test_adds_the_workspace_with_its_slug() -> None:
    workspaces = FakeWorkspaces()
    uow = fake_uow(CreateWorkspaceUnitOfWork, workspaces=workspaces)

    workspace = await handle(CreateWorkspace("Blue Harbor"), uow)

    assert workspaces.added == [workspace]
    assert (workspace.name, workspace.slug) == ("Blue Harbor", "blueharbor")


async def test_a_name_reading_like_a_taken_one_is_refused() -> None:
    workspaces = FakeWorkspaces()
    uow = fake_uow(CreateWorkspaceUnitOfWork, workspaces=workspaces)
    await handle(CreateWorkspace("Blue Harbor"), uow)

    with pytest.raises(DomainValidationError) as exc:
        await handle(CreateWorkspace("blue harbor"), uow)

    assert exc.value.code == "workspace_taken"
    assert len(workspaces.added) == 1


async def test_a_name_without_enough_letters_is_refused() -> None:
    workspaces = FakeWorkspaces()
    uow = fake_uow(CreateWorkspaceUnitOfWork, workspaces=workspaces)

    with pytest.raises(DomainValidationError) as exc:
        await handle(CreateWorkspace("!!"), uow)

    assert exc.value.code == "workspace_name_invalid"
    assert workspaces.added == []
