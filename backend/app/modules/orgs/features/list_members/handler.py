import uuid
from dataclasses import dataclass

from app.modules.orgs.domain.org_member import OrgMember
from app.modules.orgs.features.list_members.unit_of_work import ListMembersUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class ListMembers:
    org_id: uuid.UUID


async def handle(cmd: ListMembers, actor: Actor, uow: ListMembersUnitOfWork) -> list[OrgMember]:
    """Every member of the org with their user details, earliest joined first."""
    await authorize(uow, actor, Action.ORG_MANAGE, org_id=cmd.org_id)
    memberships = await uow.memberships.list_for_org(cmd.org_id)
    users = {u.id: u for u in await uow.get_users([m.user_id for m in memberships])}
    return [
        OrgMember(m.user_id, users[m.user_id].email, users[m.user_id].full_name, m.role)
        for m in memberships
        if m.user_id in users
    ]
