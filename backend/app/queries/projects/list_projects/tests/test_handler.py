import uuid

import pytest

from app.queries.projects.list_projects import handler
from app.queries.projects.list_projects.handler import ListProjects
from app.queries.projects.list_projects.model import ProjectListItem, ProjectSort, SortDirection
from app.queries.projects.list_projects.unit_of_work import ListProjectsUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())

pytestmark = pytest.mark.usefixtures("authorized")


class FakeProjectList:
    def __init__(self, page: list[ProjectListItem], has_more: bool) -> None:
        self.page = page
        self.has_more = has_more
        self.calls: list[tuple[uuid.UUID, str, ProjectSort, SortDirection, int]] = []

    async def list_for_team(
        self,
        team_id: uuid.UUID,
        *,
        text: str,
        sort: ProjectSort,
        direction: SortDirection,
        limit: int,
    ) -> tuple[list[ProjectListItem], bool]:
        self.calls.append((team_id, text, sort, direction, limit))
        return self.page, self.has_more


def _cmd(team_id: uuid.UUID, limit: int = 25) -> ListProjects:
    return ListProjects(team_id, "api", ProjectSort.NAME, SortDirection.DESC, limit)


async def test_passes_search_sort_and_limit_and_returns_the_page() -> None:
    team_id = uuid.uuid4()
    page = [ProjectListItem(uuid.uuid4(), team_id, "API", "Public API")]
    projects = FakeProjectList(page, True)
    uow = fake_uow(ListProjectsUnitOfWork, project_list=projects)

    result = await handler.handle(_cmd(team_id, limit=7), ACTOR, uow)

    assert (result.projects, result.has_more) == (page, True)
    assert projects.calls == [(team_id, "api", ProjectSort.NAME, SortDirection.DESC, 7)]


@pytest.fixture
def authorized(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)


async def test_denied_actor_is_rejected_before_the_query_runs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    team_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    spy = stub_authorize(monkeypatch, PermissionDenied())
    fake = FakeProjectList([], False)
    uow = fake_uow(ListProjectsUnitOfWork, project_list=fake)

    with pytest.raises(PermissionDenied):
        await handler.handle(_cmd(team_id), actor, uow)

    assert spy.calls == [(actor, Action.TEAM_READ, team_id)]
    assert fake.calls == []
