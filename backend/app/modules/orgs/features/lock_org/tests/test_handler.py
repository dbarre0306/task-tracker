import uuid

from app.modules.orgs.features.lock_org import handler
from app.modules.orgs.features.lock_org.handler import LockOrg
from app.modules.orgs.features.lock_org.unit_of_work import LockOrgUnitOfWork
from tests.helpers.uow import fake_uow


class FakeOrgs:
    def __init__(self, *org_ids: uuid.UUID) -> None:
        self.org_ids = set(org_ids)
        self.locked: list[uuid.UUID] = []

    async def lock(self, org_id: uuid.UUID) -> bool:
        self.locked.append(org_id)
        return org_id in self.org_ids


async def test_locks_the_org() -> None:
    org_id = uuid.uuid4()
    orgs = FakeOrgs(org_id)

    assert await handler.handle(LockOrg(org_id), fake_uow(LockOrgUnitOfWork, orgs=orgs)) is True
    assert orgs.locked == [org_id]


async def test_unknown_org_is_false() -> None:
    uow = fake_uow(LockOrgUnitOfWork, orgs=FakeOrgs())

    assert await handler.handle(LockOrg(uuid.uuid4()), uow) is False
