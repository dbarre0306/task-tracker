import uuid
from dataclasses import dataclass

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.features.remove_member.unit_of_work import RemoveMemberUnitOfWork
from app.shared.domain.errors import DomainValidationError, NotFound


@dataclass(frozen=True)
class RemoveMember:
    org_id: uuid.UUID
    user_id: uuid.UUID


def is_last_owner(owners: list[Membership], user_id: uuid.UUID) -> bool:
    """Whether the user is the org's one and only owner."""
    return [o.user_id for o in owners] == [user_id]


async def handle(cmd: RemoveMember, uow: RemoveMemberUnitOfWork) -> None:
    """Take the user out of the org, which ends their access to it."""
    owners = await uow.memberships.lock_owners(cmd.org_id)
    membership = await uow.memberships.get(cmd.user_id, cmd.org_id)
    if membership is None:
        raise NotFound("member")
    if is_last_owner(owners, cmd.user_id):
        raise DomainValidationError("last_owner", "An organization needs at least one owner.")
    await uow.memberships.remove(membership)
