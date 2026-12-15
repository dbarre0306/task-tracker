import uuid

from app.modules.teams.features.remove_member.handler import RemoveMember, handle
from app.modules.teams.features.remove_member.unit_of_work import RemoveMemberUnitOfWork
from app.persistence.unit_of_work import UnitOfWork


async def remove_member(
    uow: UnitOfWork, *, team_id: uuid.UUID, user_id: uuid.UUID, actor_id: uuid.UUID
) -> None:
    """Call from another module with the caller's unit of work, after authorizing the actor to
    manage the team; never commits. `NotFound` for a non-member, `last_owner` for the only owner.
    """
    await handle(RemoveMember(team_id, user_id, actor_id), uow.derive(RemoveMemberUnitOfWork))
