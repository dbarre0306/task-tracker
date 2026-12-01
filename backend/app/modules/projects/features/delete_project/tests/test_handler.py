import uuid
from datetime import UTC, datetime

import pytest

from app.modules.projects.domain.project import Project
from app.modules.projects.features.delete_project import handler
from app.modules.projects.features.delete_project.handler import DeleteProject
from app.modules.projects.features.delete_project.unit_of_work import DeleteProjectUnitOfWork
from app.shared.domain.errors import NotFound
from tests.helpers.uow import fake_uow

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


class FakeProjects:
    def __init__(self, *projects: Project) -> None:
        self.projects = list(projects)

    async def get_by_key(self, org_id: uuid.UUID, key: str) -> Project | None:
        return next((p for p in self.projects if (p.org_id, p.key) == (org_id, key)), None)


async def test_marks_the_project_deleted_and_leaves_the_others() -> None:
    org_id = uuid.uuid4()
    api, web = Project(org_id, "API", "Public API"), Project(org_id, "WEB", "Web")
    uow = fake_uow(DeleteProjectUnitOfWork, projects=FakeProjects(api, web))

    await handler.handle(DeleteProject(org_id, "API", NOW), uow)

    assert api.deleted_at == NOW
    assert web.deleted_at is None


async def test_unknown_key_is_not_found() -> None:
    uow = fake_uow(DeleteProjectUnitOfWork, projects=FakeProjects())

    with pytest.raises(NotFound):
        await handler.handle(DeleteProject(uuid.uuid4(), "API", NOW), uow)


async def test_same_key_in_another_org_is_not_found_and_untouched() -> None:
    other = Project(uuid.uuid4(), "API", "Elsewhere")
    uow = fake_uow(DeleteProjectUnitOfWork, projects=FakeProjects(other))

    with pytest.raises(NotFound):
        await handler.handle(DeleteProject(uuid.uuid4(), "API", NOW), uow)

    assert other.deleted_at is None
