from dataclasses import dataclass

from app.modules.orgs.domain.org_with_role import OrgWithRole
from app.modules.orgs.features.list_my_orgs.unit_of_work import ListMyOrgsUnitOfWork
from app.shared.actor import Actor


@dataclass(frozen=True)
class ListMyOrgs:
    cursor: str
    limit: int


async def handle(
    cmd: ListMyOrgs, actor: Actor, uow: ListMyOrgsUnitOfWork
) -> tuple[list[OrgWithRole], str]:
    """One page of the actor's orgs and the cursor for the next page (`""` on the last)."""
    return await uow.memberships.list_for_user(
        actor.user_id, limit=cmd.limit, cursor=cmd.cursor or None
    )
