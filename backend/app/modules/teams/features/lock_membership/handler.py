import uuid
from dataclasses import dataclass

from app.modules.teams.domain.membership import Membership
from app.modules.teams.features.lock_membership.unit_of_work import LockMembershipUnitOfWork


@dataclass(frozen=True)
class LockMembership:
    user_id: uuid.UUID
    team_id: uuid.UUID


async def handle(cmd: LockMembership, uow: LockMembershipUnitOfWork) -> Membership | None:
    """The user's membership of the team, row-locked until the transaction ends; None if they are
    not a member.

    Writes that put a task in progress for someone take this lock before counting their work in
    progress, so they queue up here and each count sees the ones before it. It is the second lock
    in the order project → membership → tasks.
    """
    return await uow.memberships.lock(cmd.user_id, cmd.team_id)
