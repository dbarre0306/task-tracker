import uuid

import pytest

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.org_member import OrgMember
from app.modules.orgs.features.list_members import handler
from app.modules.orgs.features.list_members.handler import ListMembers
from app.modules.orgs.features.list_members.unit_of_work import ListMembersUnitOfWork
from app.modules.users.features.get_users.local_endpoint import UserDTO
from app.shared.actor import Actor
from app.shared.domain.errors import PermissionDenied
from app.shared.domain.permissions import Action, Role
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())

pytestmark = pytest.mark.usefixtures("authorized")


class FakeMemberships:
    def __init__(self, *memberships: Membership) -> None:
        self.memberships = list(memberships)

    async def list_for_org(self, org_id: uuid.UUID) -> list[Membership]:
        return [m for m in self.memberships if m.org_id == org_id]


def _dto(name: str) -> UserDTO:
    return UserDTO(id=uuid.uuid4(), email=f"{name}@x.com", full_name=name, is_active=True)


def _fake_get_users(*dtos: UserDTO):  # type: ignore[no-untyped-def]
    async def get_users(user_ids: list[uuid.UUID]) -> list[UserDTO]:
        return [d for d in dtos if d.id in user_ids]

    return get_users


async def test_lists_members_with_their_user_details_and_role() -> None:
    org_id = uuid.uuid4()
    ann, bob = _dto("ann"), _dto("bob")
    uow = fake_uow(
        ListMembersUnitOfWork,
        memberships=FakeMemberships(
            Membership(ann.id, org_id, Role.OWNER), Membership(bob.id, org_id, Role.VIEWER)
        ),
        get_users=_fake_get_users(ann, bob),
    )

    members = await handler.handle(ListMembers(org_id), ACTOR, uow)

    assert members == [
        OrgMember(ann.id, "ann@x.com", "ann", Role.OWNER),
        OrgMember(bob.id, "bob@x.com", "bob", Role.VIEWER),
    ]


async def test_keeps_the_order_of_the_memberships() -> None:
    org_id = uuid.uuid4()
    ann, bob = _dto("ann"), _dto("bob")
    uow = fake_uow(
        ListMembersUnitOfWork,
        memberships=FakeMemberships(
            Membership(bob.id, org_id, Role.CONTRIBUTOR), Membership(ann.id, org_id, Role.OWNER)
        ),
        # The users lookup makes no promise about order.
        get_users=_fake_get_users(ann, bob),
    )

    members = await handler.handle(ListMembers(org_id), ACTOR, uow)

    assert [m.full_name for m in members] == ["bob", "ann"]


async def test_org_without_memberships_has_no_members() -> None:
    uow = fake_uow(
        ListMembersUnitOfWork, memberships=FakeMemberships(), get_users=_fake_get_users()
    )

    assert await handler.handle(ListMembers(uuid.uuid4()), ACTOR, uow) == []


@pytest.fixture
def authorized(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch, handler)


async def test_denied_actor_is_rejected_before_anything_else(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    org_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    spy = stub_authorize(monkeypatch, handler, PermissionDenied())
    uow = fake_uow(ListMembersUnitOfWork)  # no fakes: any repository access would fail

    with pytest.raises(PermissionDenied):
        await handler.handle(ListMembers(org_id), actor, uow)

    assert spy.calls == [(actor, Action.ORG_MANAGE, org_id)]
