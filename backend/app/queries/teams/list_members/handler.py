import uuid
from dataclasses import dataclass

from app.queries.teams.list_members.model import Member
from app.queries.teams.list_members.unit_of_work import ListMembersUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class ListMembers:
    team_id: uuid.UUID


async def handle(cmd: ListMembers, actor: Actor, uow: ListMembersUnitOfWork) -> list[Member]:
    """Every member of the team with their user details, earliest joined first. Owners only."""
    await uow.authorize(actor, Action.TEAM_MANAGE, team_id=cmd.team_id)
    return await uow.member_list.list_for_team(cmd.team_id)
