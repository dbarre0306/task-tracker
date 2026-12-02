import uuid

import pytest

from app.queries.projects.list_projects import handler
from app.queries.projects.list_projects.handler import ListProjects
from app.queries.projects.list_projects.model import ProjectListItem
from app.queries.projects.list_projects.unit_of_work import ListProjectsUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())

pytestmark = pytest.mark.usefixtures("authorized")


class FakeProjectList:
    def __init__(self, page: list[ProjectListItem], next_cursor: str) -> None:
        self.page = page
        self.next_cursor = next_cursor
        self.calls: list[tuple[uuid.UUID, int, str | None]] = []

    async def list_for_org(
        self, org_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[ProjectListItem], str]:
        self.calls.append((org_id, limit, cursor))
        return self.page, self.next_cursor


async def test_passes_org_limit_and_cursor_and_returns_the_page() -> None:
    org_id = uuid.uuid4()
    page = [ProjectListItem(uuid.uuid4(), org_id, "API", "Public API")]
    projects = FakeProjectList(page, "next")
    uow = fake_uow(ListProjectsUnitOfWork, project_list=projects)

    result = await handler.handle(ListProjects(org_id, cursor="abc", limit=7), ACTOR, uow)

    assert (result.projects, result.next_cursor) == (page, "next")
    assert projects.calls == [(org_id, 7, "abc")]


async def test_empty_cursor_means_first_page() -> None:
    projects = FakeProjectList([], "")
    uow = fake_uow(ListProjectsUnitOfWork, project_list=projects)

    await handler.handle(ListProjects(uuid.uuid4(), cursor="", limit=25), ACTOR, uow)

    assert projects.calls[0][2] is None


@pytest.fixture
def authorized(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch, handler)


async def test_denied_actor_is_rejected_before_the_query_runs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    org_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    spy = stub_authorize(monkeypatch, handler, PermissionDenied())
    fake = FakeProjectList([], "")
    uow = fake_uow(ListProjectsUnitOfWork, project_list=fake)

    with pytest.raises(PermissionDenied):
        await handler.handle(ListProjects(org_id, cursor="", limit=5), actor, uow)

    assert spy.calls == [(actor, Action.ORG_READ, org_id)]
    assert fake.calls == []
