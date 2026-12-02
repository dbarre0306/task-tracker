import uuid

import pytest

from app.queries.orgs.get_org import handler
from app.queries.orgs.get_org.handler import GetOrg
from app.queries.orgs.get_org.model import OrgDetail
from app.queries.orgs.get_org.unit_of_work import GetOrgUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())

pytestmark = pytest.mark.usefixtures("authorized")


class FakeOrgDetail:
    def __init__(self, *orgs: OrgDetail) -> None:
        self.orgs = {o.id: o for o in orgs}
        self.asked: list[uuid.UUID] = []

    async def get(self, org_id: uuid.UUID) -> OrgDetail | None:
        self.asked.append(org_id)
        return self.orgs.get(org_id)


async def test_returns_the_org() -> None:
    org = OrgDetail(uuid.uuid4(), "Acme", "acme")
    uow = fake_uow(GetOrgUnitOfWork, org_detail=FakeOrgDetail(org))

    assert await handler.handle(GetOrg(org.id), ACTOR, uow) is org


async def test_missing_org_is_not_found() -> None:
    uow = fake_uow(GetOrgUnitOfWork, org_detail=FakeOrgDetail())

    with pytest.raises(NotFound):
        await handler.handle(GetOrg(uuid.uuid4()), ACTOR, uow)


@pytest.fixture
def authorized(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch, handler)


async def test_denied_actor_is_rejected_before_the_query_runs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    org_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    spy = stub_authorize(monkeypatch, handler, PermissionDenied())
    fake = FakeOrgDetail()
    uow = fake_uow(GetOrgUnitOfWork, org_detail=fake)

    with pytest.raises(PermissionDenied):
        await handler.handle(GetOrg(org_id), actor, uow)

    assert spy.calls == [(actor, Action.ORG_READ, org_id)]
    assert fake.asked == []
