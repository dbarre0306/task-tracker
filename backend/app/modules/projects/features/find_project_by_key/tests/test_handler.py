import uuid

from app.modules.projects.domain.project import Project
from app.modules.projects.features.find_project_by_key import handler
from app.modules.projects.features.find_project_by_key.handler import FindProjectByKey
from app.modules.projects.features.find_project_by_key.unit_of_work import (
    FindProjectByKeyUnitOfWork,
)
from tests.helpers.uow import fake_uow


class FakeProjects:
    def __init__(self, *projects: Project) -> None:
        self._projects = projects

    async def get_by_key(self, team_id: uuid.UUID, key: str) -> Project | None:
        return next((p for p in self._projects if (p.team_id, p.key) == (team_id, key)), None)


async def test_finds_the_teams_project_with_that_key() -> None:
    team_id = uuid.uuid4()
    api = Project(team_id, "API", "Public API")
    uow = fake_uow(FindProjectByKeyUnitOfWork, projects=FakeProjects(api))

    assert await handler.handle(FindProjectByKey(team_id, "API"), uow) is api


async def test_same_key_in_another_team_finds_nothing() -> None:
    other = Project(uuid.uuid4(), "API", "Elsewhere")
    uow = fake_uow(FindProjectByKeyUnitOfWork, projects=FakeProjects(other))

    assert await handler.handle(FindProjectByKey(uuid.uuid4(), "API"), uow) is None
