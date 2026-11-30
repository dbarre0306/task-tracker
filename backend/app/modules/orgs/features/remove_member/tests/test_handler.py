import uuid

import pytest

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.features.remove_member import handler
from app.modules.orgs.features.remove_member.handler import RemoveMember
from app.modules.orgs.features.remove_member.unit_of_work import RemoveMemberUnitOfWork
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Role
from tests.helpers.uow import fake_uow


class FakeMemberships:
    def __init__(self, *existing: Membership) -> None:
        self.rows = list(existing)

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> Membership | None:
        return next((m for m in self.rows if (m.user_id, m.org_id) == (user_id, org_id)), None)

    async def remove(self, membership: Membership) -> None:
        self.rows.remove(membership)


async def test_removes_the_membership() -> None:
    org_id, user_id = uuid.uuid4(), uuid.uuid4()
    other = Membership(uuid.uuid4(), org_id, Role.OWNER)
    memberships = FakeMemberships(Membership(user_id, org_id, Role.MEMBER), other)
    uow = fake_uow(RemoveMemberUnitOfWork, memberships=memberships)

    await handler.handle(RemoveMember(org_id, user_id), uow)

    assert memberships.rows == [other]


async def test_non_member_is_not_found() -> None:
    user_id = uuid.uuid4()
    memberships = FakeMemberships(Membership(user_id, uuid.uuid4(), Role.MEMBER))
    uow = fake_uow(RemoveMemberUnitOfWork, memberships=memberships)

    with pytest.raises(NotFound):
        await handler.handle(RemoveMember(uuid.uuid4(), user_id), uow)

    assert len(memberships.rows) == 1
