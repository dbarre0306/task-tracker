import uuid

from app.modules.teams.features.add_member.handler import AddMember, handle
from app.modules.teams.features.add_member.unit_of_work import AddMemberUnitOfWork
from app.persistence.unit_of_work import UnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Role


async def add_member(
    uow: UnitOfWork, actor_id: uuid.UUID, team_id: uuid.UUID, user_id: uuid.UUID, role: Role
) -> None:
    """Give the workspace's user the role in the team, as `teams.addMember` does
    for the actor (an owner of it), in the caller's transaction. Never commits."""
    await handle(
        AddMember(team_id, user_id, role), Actor(actor_id), uow.derive(AddMemberUnitOfWork)
    )
