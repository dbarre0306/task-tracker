import uuid

import pytest

from app.modules.projects.domain.project import Project
from app.modules.projects.features.rename_project import handler
from app.modules.projects.features.rename_project.handler import RenameProject
from app.modules.projects.features.rename_project.unit_of_work import RenameProjectUnitOfWork
from app.shared.domain.errors import NotFound
from tests.helpers.uow import fake_uow


class FakeProjects:
    def __init__(self, *projects: Project) -> None:
        self.projects = list(projects)

    async def get_by_key(self, org_id: uuid.UUID, key: str) -> Project | None:
        return next((p for p in self.projects if (p.org_id, p.key) == (org_id, key)), None)


async def test_renames_the_project_and_keeps_its_key() -> None:
    org_id = uuid.uuid4()
    api, web = Project(org_id, "API", "Public API"), Project(org_id, "WEB", "Web")
    uow = fake_uow(RenameProjectUnitOfWork, projects=FakeProjects(api, web))

    renamed = await handler.handle(RenameProject(org_id, "API", "Partner API"), uow)

    assert renamed is api
    assert (api.key, api.name) == ("API", "Partner API")
    assert web.name == "Web"


async def test_unknown_key_is_not_found() -> None:
    uow = fake_uow(RenameProjectUnitOfWork, projects=FakeProjects())

    with pytest.raises(NotFound):
        await handler.handle(RenameProject(uuid.uuid4(), "API", "New"), uow)


async def test_same_key_in_another_org_is_not_found_and_untouched() -> None:
    other = Project(uuid.uuid4(), "API", "Elsewhere")
    uow = fake_uow(RenameProjectUnitOfWork, projects=FakeProjects(other))

    with pytest.raises(NotFound):
        await handler.handle(RenameProject(uuid.uuid4(), "API", "New"), uow)

    assert other.name == "Elsewhere"
