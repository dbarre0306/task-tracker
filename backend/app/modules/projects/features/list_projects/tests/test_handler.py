import uuid

from app.modules.projects.domain.project import Project
from app.modules.projects.features.list_projects import handler
from app.modules.projects.features.list_projects.handler import ListProjects
from app.modules.projects.features.list_projects.unit_of_work import ListProjectsUnitOfWork
from tests.helpers.uow import fake_uow


class FakeProjects:
    def __init__(self, page: list[Project], next_cursor: str) -> None:
        self.page = page
        self.next_cursor = next_cursor
        self.calls: list[tuple[uuid.UUID, int, str | None]] = []

    async def list_for_org(
        self, org_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[Project], str]:
        self.calls.append((org_id, limit, cursor))
        return self.page, self.next_cursor


async def test_passes_org_limit_and_cursor_and_returns_the_page() -> None:
    org_id = uuid.uuid4()
    page = [Project(org_id, "API", "Public API")]
    projects = FakeProjects(page, "next")
    uow = fake_uow(ListProjectsUnitOfWork, projects=projects)

    result = await handler.handle(ListProjects(org_id, cursor="abc", limit=7), uow)

    assert result == (page, "next")
    assert projects.calls == [(org_id, 7, "abc")]


async def test_empty_cursor_means_first_page() -> None:
    projects = FakeProjects([], "")
    uow = fake_uow(ListProjectsUnitOfWork, projects=projects)

    await handler.handle(ListProjects(uuid.uuid4(), cursor="", limit=25), uow)

    assert projects.calls[0][2] is None
