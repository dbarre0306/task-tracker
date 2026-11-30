import uuid
from dataclasses import dataclass

from app.modules.orgs.features.remove_member.unit_of_work import RemoveMemberUnitOfWork
from app.shared.domain.errors import NotFound


@dataclass(frozen=True)
class RemoveMember:
    org_id: uuid.UUID
    user_id: uuid.UUID


async def handle(cmd: RemoveMember, uow: RemoveMemberUnitOfWork) -> None:
    """Take the user out of the org, which ends their access to it."""
    membership = await uow.memberships.get(cmd.user_id, cmd.org_id)
    if membership is None:
        raise NotFound("member")
    await uow.memberships.remove(membership)
