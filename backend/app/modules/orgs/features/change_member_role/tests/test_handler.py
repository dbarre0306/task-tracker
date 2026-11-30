import uuid

import pytest

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.org_member import OrgMember
from app.modules.orgs.features.change_member_role import handler
from app.modules.orgs.features.change_member_role.handler import ChangeMemberRole
from app.modules.orgs.features.change_member_role.unit_of_work import ChangeMemberRoleUnitOfWork
from app.modules.users.features.get_user.local_endpoint import UserDTO
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Role
from tests.helpers.uow import fake_uow


class FakeMemberships:
    def __init__(self, *existing: Membership) -> None:
        self.rows = list(existing)

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> Membership | None:
        return next((m for m in self.rows if (m.user_id, m.org_id) == (user_id, org_id)), None)


def _ann() -> UserDTO:
    return UserDTO(id=uuid.uuid4(), email="ann@x.com", full_name="Ann", is_active=True)


def _fake_get_user(*dtos: UserDTO):  # type: ignore[no-untyped-def]
    async def get_user(user_id: uuid.UUID) -> UserDTO | None:
        return next((d for d in dtos if d.id == user_id), None)

    return get_user


async def test_changes_the_role_and_returns_the_member() -> None:
    org_id, ann = uuid.uuid4(), _ann()
    membership = Membership(ann.id, org_id, Role.MEMBER)
    uow = fake_uow(
        ChangeMemberRoleUnitOfWork,
        memberships=FakeMemberships(membership),
        get_user=_fake_get_user(ann),
    )

    member = await handler.handle(ChangeMemberRole(org_id, ann.id, Role.VIEWER), uow)

    assert member == OrgMember(ann.id, "ann@x.com", "Ann", Role.VIEWER)
    assert membership.role == Role.VIEWER


async def test_non_member_is_not_found() -> None:
    ann = _ann()
    uow = fake_uow(
        ChangeMemberRoleUnitOfWork,
        memberships=FakeMemberships(Membership(ann.id, uuid.uuid4(), Role.MEMBER)),
        get_user=_fake_get_user(ann),
    )

    with pytest.raises(NotFound):
        await handler.handle(ChangeMemberRole(uuid.uuid4(), ann.id, Role.OWNER), uow)
