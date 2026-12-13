import uuid

from app.modules.orgs.features.add_member.handler import AddMember, handle
from app.modules.orgs.features.add_member.unit_of_work import AddMemberUnitOfWork
from app.persistence.unit_of_work import UnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Role


async def add_member(
    uow: UnitOfWork, actor_id: uuid.UUID, org_id: uuid.UUID, email: str, role: Role
) -> None:
    """Give the workspace's user with this email the role in the org, as `orgs.addMember` does
    for the actor (an owner of it), in the caller's transaction. Never commits."""
    await handle(AddMember(org_id, email, role), Actor(actor_id), uow.derive(AddMemberUnitOfWork))
