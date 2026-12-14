import uuid

from app.modules.projects.features.list_project_ids import handler
from app.modules.projects.features.list_project_ids.handler import ListProjectIds
from app.modules.projects.features.list_project_ids.unit_of_work import ListProjectIdsUnitOfWork
from tests.helpers.uow import fake_uow


class FakeProjects:
    def __init__(self, ids_by_team: dict[uuid.UUID, list[uuid.UUID]]) -> None:
        self._ids_by_team = ids_by_team

    async def live_ids_in_team(self, team_id: uuid.UUID) -> list[uuid.UUID]:
        return self._ids_by_team.get(team_id, [])


async def test_returns_the_teams_project_ids() -> None:
    team_id, ids = uuid.uuid4(), [uuid.uuid4(), uuid.uuid4()]
    uow = fake_uow(ListProjectIdsUnitOfWork, projects=FakeProjects({team_id: ids}))

    assert await handler.handle(ListProjectIds(team_id), uow) == ids
    assert await handler.handle(ListProjectIds(uuid.uuid4()), uow) == []
