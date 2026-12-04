import uuid

import pytest

from app.modules.projects.domain.project import Project
from app.modules.projects.features.lock_project import handler
from app.modules.projects.features.lock_project.handler import LockProject
from app.modules.projects.features.lock_project.unit_of_work import LockProjectUnitOfWork
from app.shared.domain.errors import NotFound
from tests.helpers.uow import fake_uow


class FakeProjects:
    def __init__(self, *projects: Project) -> None:
        self._by_id = {p.id: p for p in projects}
        self.locked: list[uuid.UUID] = []

    async def lock(self, project_id: uuid.UUID) -> Project | None:
        self.locked.append(project_id)
        return self._by_id.get(project_id)


async def test_locks_the_project() -> None:
    project = Project(uuid.uuid4(), "API", "Public API")
    projects = FakeProjects(project)

    await handler.handle(
        LockProject(project.id), fake_uow(LockProjectUnitOfWork, projects=projects)
    )

    assert projects.locked == [project.id]


async def test_unknown_project_is_not_found() -> None:
    uow = fake_uow(LockProjectUnitOfWork, projects=FakeProjects())

    with pytest.raises(NotFound):
        await handler.handle(LockProject(uuid.uuid4()), uow)
