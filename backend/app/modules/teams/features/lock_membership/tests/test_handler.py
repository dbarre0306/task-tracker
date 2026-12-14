import uuid

from app.modules.teams.domain.membership import Membership
from app.modules.teams.features.lock_membership import handler
from app.modules.teams.features.lock_membership.handler import LockMembership
from app.modules.teams.features.lock_membership.unit_of_work import LockMembershipUnitOfWork
from app.shared.domain.permissions import Role
from tests.helpers.uow import fake_uow


class FakeMemberships:
    def __init__(self, *rows: Membership) -> None:
        self.rows = list(rows)
        self.locked: list[tuple[uuid.UUID, uuid.UUID]] = []

    async def lock(self, user_id: uuid.UUID, team_id: uuid.UUID) -> Membership | None:
        self.locked.append((user_id, team_id))
        return next((m for m in self.rows if (m.user_id, m.team_id) == (user_id, team_id)), None)


async def test_locks_and_returns_the_membership() -> None:
    membership = Membership(uuid.uuid4(), uuid.uuid4(), Role.CONTRIBUTOR, wip_limit=2)
    memberships = FakeMemberships(membership)
    uow = fake_uow(LockMembershipUnitOfWork, memberships=memberships)

    found = await handler.handle(LockMembership(membership.user_id, membership.team_id), uow)

    assert found is membership
    assert memberships.locked == [(membership.user_id, membership.team_id)]


async def test_non_member_is_none() -> None:
    uow = fake_uow(LockMembershipUnitOfWork, memberships=FakeMemberships())

    assert await handler.handle(LockMembership(uuid.uuid4(), uuid.uuid4()), uow) is None
