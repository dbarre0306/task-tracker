from dataclasses import dataclass

from app.queries.orgs.list_my_orgs.model import OrgListItem
from app.queries.orgs.list_my_orgs.unit_of_work import ListMyOrgsUnitOfWork
from app.shared.actor import Actor


@dataclass(frozen=True)
class ListMyOrgs:
    cursor: str
    limit: int


@dataclass(frozen=True)
class OrgPage:
    orgs: list[OrgListItem]
    next_cursor: str


async def handle(cmd: ListMyOrgs, actor: Actor, uow: ListMyOrgsUnitOfWork) -> OrgPage:
    """One page of the actor's orgs and the cursor for the next page (`""` on the last).

    A person lists only their own orgs, so there is nothing to authorize.
    """
    orgs, next_cursor = await uow.my_orgs.list_for_user(
        actor.user_id, limit=cmd.limit, cursor=cmd.cursor or None
    )
    return OrgPage(orgs, next_cursor)
