import uuid

from app.modules.projects.domain.project import Project
from app.modules.projects.features.list_projects import handler
from app.modules.projects.features.list_projects.handler import ListProjects
from app.modules.projects.features.list_projects.unit_of_work import ListProjectsUnitOfWork
from tests.helpers.uow import fake_uow


class FakeProjects:
    def __init__(self, *projects: Project) -> None:
        self.projects = list(projects)

    async def list_for_org(self, org_id: uuid.UUID) -> list[Project]:
        return sorted((p for p in self.projects if p.org_id == org_id), key=lambda p: p.key)


async def test_lists_the_projects_of_the_org() -> None:
    org_id = uuid.uuid4()
    api, web = Project(org_id, "API", "Public API"), Project(org_id, "WEB", "Website")
    other = Project(uuid.uuid4(), "OTH", "Elsewhere")
    uow = fake_uow(ListProjectsUnitOfWork, projects=FakeProjects(web, other, api))

    assert await handler.handle(ListProjects(org_id), uow) == [api, web]


async def test_org_without_projects_has_none() -> None:
    uow = fake_uow(ListProjectsUnitOfWork, projects=FakeProjects())

    assert await handler.handle(ListProjects(uuid.uuid4()), uow) == []
