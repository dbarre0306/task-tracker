import uuid
from dataclasses import dataclass

from app.queries.orgs.list_members.model import Member
from app.queries.orgs.list_members.unit_of_work import ListMembersUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class ListMembers:
    org_id: uuid.UUID


async def handle(cmd: ListMembers, actor: Actor, uow: ListMembersUnitOfWork) -> list[Member]:
    """Every member of the org with their user details, earliest joined first. Owners only."""
    await authorize(uow, actor, Action.ORG_MANAGE, org_id=cmd.org_id)
    return await uow.member_list.list_for_org(cmd.org_id)
