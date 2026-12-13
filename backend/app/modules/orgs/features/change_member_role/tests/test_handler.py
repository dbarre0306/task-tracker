import uuid
from typing import Any

import pytest

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.org_member import OrgMember
from app.modules.orgs.features.change_member_role import handler
from app.modules.orgs.features.change_member_role.handler import ChangeMemberRole
from app.modules.orgs.features.change_member_role.unit_of_work import ChangeMemberRoleUnitOfWork
from app.modules.users.features.get_user.local_endpoint import UserDTO
from app.shared.actor import Actor
from app.shared.domain.errors import DomainValidationError, NotFound, PermissionDenied
from app.shared.domain.permissions import Action, Role
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

WORKSPACE_ID = uuid.uuid4()

ACTOR = Actor(uuid.uuid4())

pytestmark = pytest.mark.usefixtures("authorized")


class Recorder:
    """Stands in for the unit of work's `record_entry`."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def __call__(self, **kwargs: Any) -> None:
        self.calls.append(kwargs)


class FakeMemberships:
    def __init__(self, *existing: Membership) -> None:
        self.rows = list(existing)

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> Membership | None:
        return next((m for m in self.rows if (m.user_id, m.org_id) == (user_id, org_id)), None)

    async def lock_owners(self, org_id: uuid.UUID) -> list[Membership]:
        return [m for m in self.rows if m.org_id == org_id and m.role == Role.OWNER]


def _ann() -> UserDTO:
    return UserDTO(
        id=uuid.uuid4(),
        email="ann@x.com",
        full_name="Ann",
        workspace_id=WORKSPACE_ID,
        is_active=True,
    )


def _fake_get_user(*dtos: UserDTO):  # type: ignore[no-untyped-def]
    async def get_user(user_id: uuid.UUID) -> UserDTO | None:
        return next((d for d in dtos if d.id == user_id), None)

    return get_user


async def test_changes_the_role_and_returns_the_member() -> None:
    org_id, ann = uuid.uuid4(), _ann()
    membership = Membership(ann.id, org_id, Role.CONTRIBUTOR)
    uow = fake_uow(
        ChangeMemberRoleUnitOfWork,
        record_entry=Recorder(),
        memberships=FakeMemberships(membership),
        get_user=_fake_get_user(ann),
    )

    member = await handler.handle(ChangeMemberRole(org_id, ann.id, Role.VIEWER), ACTOR, uow)

    assert member == OrgMember(ann.id, "ann@x.com", "Ann", Role.VIEWER, 3)
    assert membership.role == Role.VIEWER


async def test_non_member_is_not_found() -> None:
    ann = _ann()
    uow = fake_uow(
        ChangeMemberRoleUnitOfWork,
        record_entry=Recorder(),
        memberships=FakeMemberships(Membership(ann.id, uuid.uuid4(), Role.CONTRIBUTOR)),
        get_user=_fake_get_user(ann),
    )

    with pytest.raises(NotFound):
        await handler.handle(ChangeMemberRole(uuid.uuid4(), ann.id, Role.OWNER), ACTOR, uow)


async def test_the_only_owner_cannot_be_demoted() -> None:
    org_id, ann = uuid.uuid4(), _ann()
    membership = Membership(ann.id, org_id, Role.OWNER)
    uow = fake_uow(
        ChangeMemberRoleUnitOfWork,
        record_entry=Recorder(),
        memberships=FakeMemberships(membership),
        get_user=_fake_get_user(ann),
    )

    with pytest.raises(DomainValidationError) as exc:
        await handler.handle(ChangeMemberRole(org_id, ann.id, Role.CONTRIBUTOR), ACTOR, uow)

    assert exc.value.code == "last_owner"
    assert membership.role == Role.OWNER


async def test_an_owner_can_be_demoted_while_another_owner_remains() -> None:
    org_id, ann = uuid.uuid4(), _ann()
    membership = Membership(ann.id, org_id, Role.OWNER)
    uow = fake_uow(
        ChangeMemberRoleUnitOfWork,
        record_entry=Recorder(),
        memberships=FakeMemberships(membership, Membership(uuid.uuid4(), org_id, Role.OWNER)),
        get_user=_fake_get_user(ann),
    )

    await handler.handle(ChangeMemberRole(org_id, ann.id, Role.VIEWER), ACTOR, uow)

    assert membership.role == Role.VIEWER


async def test_the_only_owner_may_be_set_to_owner_again() -> None:
    org_id, ann = uuid.uuid4(), _ann()
    uow = fake_uow(
        ChangeMemberRoleUnitOfWork,
        record_entry=Recorder(),
        memberships=FakeMemberships(Membership(ann.id, org_id, Role.OWNER)),
        get_user=_fake_get_user(ann),
    )

    member = await handler.handle(ChangeMemberRole(org_id, ann.id, Role.OWNER), ACTOR, uow)

    assert member.role == Role.OWNER


async def test_records_the_role_before_and_after() -> None:
    org_id, ann, recorder = uuid.uuid4(), _ann(), Recorder()
    membership = Membership(ann.id, org_id, Role.CONTRIBUTOR)
    uow = fake_uow(
        ChangeMemberRoleUnitOfWork,
        record_entry=recorder,
        memberships=FakeMemberships(membership),
        get_user=_fake_get_user(ann),
    )

    await handler.handle(ChangeMemberRole(org_id, ann.id, Role.VIEWER), ACTOR, uow)

    assert recorder.calls == [
        {
            "org_id": org_id,
            "actor_id": ACTOR.user_id,
            "action": "org.member_role_changed",
            "entity_type": "membership",
            "entity_id": membership.id,
            "changes": {
                "user_id": str(ann.id),
                "before": {"role": "contributor"},
                "after": {"role": "viewer"},
            },
        }
    ]


async def test_setting_the_same_role_records_nothing() -> None:
    org_id, ann, recorder = uuid.uuid4(), _ann(), Recorder()
    uow = fake_uow(
        ChangeMemberRoleUnitOfWork,
        record_entry=recorder,
        memberships=FakeMemberships(Membership(ann.id, org_id, Role.CONTRIBUTOR)),
        get_user=_fake_get_user(ann),
    )

    await handler.handle(ChangeMemberRole(org_id, ann.id, Role.CONTRIBUTOR), ACTOR, uow)

    assert recorder.calls == []


async def test_rejected_demotion_records_nothing() -> None:
    org_id, ann, recorder = uuid.uuid4(), _ann(), Recorder()
    uow = fake_uow(
        ChangeMemberRoleUnitOfWork,
        record_entry=recorder,
        memberships=FakeMemberships(Membership(ann.id, org_id, Role.OWNER)),
        get_user=_fake_get_user(ann),
    )

    with pytest.raises(DomainValidationError):
        await handler.handle(ChangeMemberRole(org_id, ann.id, Role.CONTRIBUTOR), ACTOR, uow)

    assert recorder.calls == []


@pytest.fixture
def authorized(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)


async def test_denied_actor_is_rejected_before_anything_else(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    org_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    spy = stub_authorize(monkeypatch, PermissionDenied())
    uow = fake_uow(ChangeMemberRoleUnitOfWork)  # no fakes: any repository access would fail

    with pytest.raises(PermissionDenied):
        await handler.handle(ChangeMemberRole(org_id, uuid.uuid4(), Role.VIEWER), actor, uow)

    assert spy.calls == [(actor, Action.ORG_MANAGE, org_id)]
