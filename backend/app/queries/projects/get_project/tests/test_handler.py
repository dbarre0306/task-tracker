import uuid

import pytest

from app.queries.projects.get_project import handler
from app.queries.projects.get_project.handler import GetProject
from app.queries.projects.get_project.model import ProjectDetail
from app.queries.projects.get_project.unit_of_work import GetProjectUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())

pytestmark = pytest.mark.usefixtures("authorized")


class FakeProjectDetail:
    def __init__(self, *projects: ProjectDetail) -> None:
        self.projects = list(projects)
        self.asked: list[tuple[uuid.UUID, str]] = []

    async def get_by_key(self, team_id: uuid.UUID, key: str) -> ProjectDetail | None:
        self.asked.append((team_id, key))
        return next((p for p in self.projects if (p.team_id, p.key) == (team_id, key)), None)


def _project(team_id: uuid.UUID, key: str, name: str) -> ProjectDetail:
    return ProjectDetail(uuid.uuid4(), team_id, key, name)


async def test_returns_the_project_with_that_key() -> None:
    team_id = uuid.uuid4()
    api = _project(team_id, "API", "Public API")
    uow = fake_uow(
        GetProjectUnitOfWork,
        project_detail=FakeProjectDetail(api, _project(team_id, "WEB", "Web")),
    )

    assert await handler.handle(GetProject(team_id, "API"), ACTOR, uow) is api


async def test_unknown_key_is_not_found() -> None:
    uow = fake_uow(GetProjectUnitOfWork, project_detail=FakeProjectDetail())

    with pytest.raises(NotFound):
        await handler.handle(GetProject(uuid.uuid4(), "API"), ACTOR, uow)


async def test_same_key_in_another_team_is_not_found() -> None:
    other = _project(uuid.uuid4(), "API", "Elsewhere")
    uow = fake_uow(GetProjectUnitOfWork, project_detail=FakeProjectDetail(other))

    with pytest.raises(NotFound):
        await handler.handle(GetProject(uuid.uuid4(), "API"), ACTOR, uow)


@pytest.fixture
def authorized(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)


async def test_denied_actor_is_rejected_before_the_query_runs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    team_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    spy = stub_authorize(monkeypatch, PermissionDenied())
    fake = FakeProjectDetail()
    uow = fake_uow(GetProjectUnitOfWork, project_detail=fake)

    with pytest.raises(PermissionDenied):
        await handler.handle(GetProject(team_id, "API"), actor, uow)

    assert spy.calls == [(actor, Action.TEAM_READ, team_id)]
    assert fake.asked == []
