import uuid

from app.modules.projects.features.list_project_ids import handler
from app.modules.projects.features.list_project_ids.handler import ListProjectIds
from app.modules.projects.features.list_project_ids.unit_of_work import ListProjectIdsUnitOfWork
from tests.helpers.uow import fake_uow


class FakeProjects:
    def __init__(self, ids_by_org: dict[uuid.UUID, list[uuid.UUID]]) -> None:
        self._ids_by_org = ids_by_org

    async def live_ids_in_org(self, org_id: uuid.UUID) -> list[uuid.UUID]:
        return self._ids_by_org.get(org_id, [])


async def test_returns_the_orgs_project_ids() -> None:
    org_id, ids = uuid.uuid4(), [uuid.uuid4(), uuid.uuid4()]
    uow = fake_uow(ListProjectIdsUnitOfWork, projects=FakeProjects({org_id: ids}))

    assert await handler.handle(ListProjectIds(org_id), uow) == ids
    assert await handler.handle(ListProjectIds(uuid.uuid4()), uow) == []
