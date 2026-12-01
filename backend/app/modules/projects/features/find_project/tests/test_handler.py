import uuid

from app.modules.projects.domain.project import Project
from app.modules.projects.features.find_project import handler
from app.modules.projects.features.find_project.handler import FindProject
from app.modules.projects.features.find_project.unit_of_work import FindProjectUnitOfWork
from tests.helpers.uow import fake_uow


class FakeProjects:
    def __init__(self, *projects: Project) -> None:
        self._by_id = {p.id: p for p in projects}

    async def get(self, project_id: uuid.UUID) -> Project | None:
        return self._by_id.get(project_id)


async def test_finds_the_project_by_id() -> None:
    project = Project(uuid.uuid4(), "API", "Public API")
    uow = fake_uow(FindProjectUnitOfWork, projects=FakeProjects(project))

    assert await handler.handle(FindProject(project.id), uow) is project


async def test_unknown_id_finds_nothing() -> None:
    uow = fake_uow(FindProjectUnitOfWork, projects=FakeProjects())

    assert await handler.handle(FindProject(uuid.uuid4()), uow) is None
