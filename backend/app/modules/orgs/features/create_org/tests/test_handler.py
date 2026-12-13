import uuid
from typing import Any

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.organization import Organization
from app.modules.orgs.features.create_org import handler
from app.modules.orgs.features.create_org.handler import CreateOrg
from app.modules.orgs.features.create_org.unit_of_work import CreateOrgUnitOfWork
from app.modules.users.features.get_user.local_endpoint import UserDTO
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
    """Stands in for the unit of work's `record_entry`, noting what had been added by then."""

    def __init__(self, organizations: FakeOrganizations, memberships: FakeMemberships) -> None:
        self.calls: list[dict[str, Any]] = []
        self._organizations = organizations
        self._memberships = memberships

    async def __call__(self, **kwargs: Any) -> None:
        added = (len(self._organizations.added), len(self._memberships.added))
        self.calls.append({"added": added, **kwargs})


WORKSPACE_ID = uuid.uuid4()


async def _get_user(user_id: uuid.UUID) -> UserDTO | None:
    """Every actor exists, in WORKSPACE_ID."""
    return UserDTO(
        id=user_id, email="a@x.com", full_name="A", workspace_id=WORKSPACE_ID, is_active=True
    )


def _setup() -> tuple[Any, FakeOrganizations, FakeMemberships, Any]:
    organizations, memberships = FakeOrganizations(), FakeMemberships()
    recorder = Recorder(organizations, memberships)
    uow = fake_uow(
        CreateOrgUnitOfWork,
        organizations=organizations,
        memberships=memberships,
        record_entry=recorder,
        get_user=_get_user,
    )
    return uow, organizations, memberships, recorder


async def test_creates_org_and_owner_membership() -> None:
    uow, organizations, memberships, _ = _setup()
    actor = Actor(uuid.uuid4())

    result = await handler.handle(CreateOrg("Acme", "acme"), actor, uow)

    (org,) = organizations.added
    (membership,) = memberships.added
    assert (org.name, org.slug, org.workspace_id) == ("Acme", "acme", WORKSPACE_ID)
    assert (membership.user_id, membership.org_id) == (actor.user_id, org.id)
    assert (membership.role, membership.wip_limit) == (Role.OWNER, 3)
    assert result.org is org
    assert result.role is Role.OWNER


async def test_records_audit_entry_after_org_and_membership_are_added() -> None:
    uow, organizations, _, recorder = _setup()
    actor = Actor(uuid.uuid4())

    await handler.handle(CreateOrg("Acme", "acme"), actor, uow)

    (call,) = recorder.calls
    (org,) = organizations.added
    assert call["added"] == (1, 1)
    assert call["org_id"] == org.id
    assert call["actor_id"] == actor.user_id
    assert call["action"] == "org.created"
    assert call["entity_type"] == "organization"
    assert call["entity_id"] == org.id
    assert call["changes"] == {"after": {"name": "Acme", "slug": "acme"}}
