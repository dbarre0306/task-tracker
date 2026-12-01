import uuid

from app.modules.projects.domain.project import Project
from app.modules.projects.features.create_project import handler
from app.modules.projects.features.create_project.handler import CreateProject
from app.modules.projects.features.create_project.unit_of_work import CreateProjectUnitOfWork
from tests.helpers.uow import fake_uow


class FakeProjects:
    def __init__(self) -> None:
        self.added: list[Project] = []

    async def add(self, project: Project) -> None:
        self.added.append(project)


async def test_creates_the_project_in_the_org() -> None:
    org_id = uuid.uuid4()
    projects = FakeProjects()
    uow = fake_uow(CreateProjectUnitOfWork, projects=projects)

    project = await handler.handle(CreateProject(org_id, "Public API", "API"), uow)

    assert projects.added == [project]
    assert (project.org_id, project.key, project.name) == (org_id, "API", "Public API")
