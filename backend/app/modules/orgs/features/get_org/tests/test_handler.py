import uuid

import pytest

from app.modules.orgs.domain.organization import Organization
from app.modules.orgs.features.get_org import handler
from app.modules.orgs.features.get_org.handler import GetOrg
from app.modules.orgs.features.get_org.unit_of_work import GetOrgUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())

pytestmark = pytest.mark.usefixtures("authorized")


class FakeOrganizations:
    def __init__(self, *orgs: Organization) -> None:
        self.orgs = {o.id: o for o in orgs}

    async def get(self, org_id: uuid.UUID) -> Organization | None:
        return self.orgs.get(org_id)


async def test_returns_the_org() -> None:
    org = Organization("Acme", "acme")
    uow = fake_uow(GetOrgUnitOfWork, organizations=FakeOrganizations(org))

    result = await handler.handle(GetOrg(org.id), ACTOR, uow)

    assert result is org


async def test_missing_org_is_not_found() -> None:
    uow = fake_uow(GetOrgUnitOfWork, organizations=FakeOrganizations())

    with pytest.raises(NotFound):
        await handler.handle(GetOrg(uuid.uuid4()), ACTOR, uow)


@pytest.fixture
def authorized(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch, handler)


async def test_denied_actor_is_rejected_before_anything_else(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    org_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    spy = stub_authorize(monkeypatch, handler, PermissionDenied())
    uow = fake_uow(GetOrgUnitOfWork)  # no fakes: any repository access would fail

    with pytest.raises(PermissionDenied):
        await handler.handle(GetOrg(org_id), actor, uow)

    assert spy.calls == [(actor, Action.ORG_READ, org_id)]
