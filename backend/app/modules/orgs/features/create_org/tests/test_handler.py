import uuid
from typing import Any

import pytest

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.organization import Organization
from app.modules.orgs.features.create_org import handler
from app.modules.orgs.features.create_org.handler import CreateOrg
from app.modules.orgs.features.create_org.unit_of_work import CreateOrgUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Role
from tests.helpers.uow import fake_uow


class FakeOrganizations:
    def __init__(self) -> None:
        self.added: list[Organization] = []

    async def add(self, org: Organization) -> None:
        self.added.append(org)

    async def get(self, org_id: uuid.UUID) -> Organization | None:
        return next((o for o in self.added if o.id == org_id), None)


class FakeMemberships:
    def __init__(self) -> None:
        self.added: list[Membership] = []

    async def add(self, membership: Membership) -> None:
        self.added.append(membership)


class Recorder:
    """Stands in for `record_entry`, noting what had been added by the time it ran."""

    def __init__(self, organizations: FakeOrganizations, memberships: FakeMemberships) -> None:
        self.calls: list[dict[str, Any]] = []
        self._organizations = organizations
        self._memberships = memberships

    async def __call__(self, uow: Any, **kwargs: Any) -> None:
        added = (len(self._organizations.added), len(self._memberships.added))
        self.calls.append({"uow": uow, "added": added, **kwargs})


def _setup(monkeypatch: pytest.MonkeyPatch) -> tuple[Any, FakeOrganizations, FakeMemberships, Any]:
    organizations, memberships = FakeOrganizations(), FakeMemberships()
    uow = fake_uow(CreateOrgUnitOfWork, organizations=organizations, memberships=memberships)
    recorder = Recorder(organizations, memberships)
    monkeypatch.setattr(handler, "record_entry", recorder)
    return uow, organizations, memberships, recorder


async def test_creates_org_and_owner_membership(monkeypatch: pytest.MonkeyPatch) -> None:
    uow, organizations, memberships, _ = _setup(monkeypatch)
    actor = Actor(uuid.uuid4())

    result = await handler.handle(CreateOrg("Acme", "acme"), actor, uow)

    (org,) = organizations.added
    (membership,) = memberships.added
    assert (org.name, org.slug) == ("Acme", "acme")
    assert (membership.user_id, membership.org_id) == (actor.user_id, org.id)
    assert (membership.role, membership.wip_limit) == (Role.OWNER, 3)
    assert result.org is org
    assert result.role is Role.OWNER


async def test_records_audit_entry_after_org_and_membership_are_added(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    uow, organizations, _, recorder = _setup(monkeypatch)
    actor = Actor(uuid.uuid4())

    await handler.handle(CreateOrg("Acme", "acme"), actor, uow)

    (call,) = recorder.calls
    (org,) = organizations.added
    assert call["added"] == (1, 1)
    assert call["uow"] is uow
    assert call["org_id"] == org.id
    assert call["actor_id"] == actor.user_id
    assert call["action"] == "org.created"
    assert call["entity_type"] == "organization"
    assert call["entity_id"] == org.id
    assert call["changes"] == {"after": {"name": "Acme", "slug": "acme"}}
