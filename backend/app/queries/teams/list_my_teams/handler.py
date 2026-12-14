from dataclasses import dataclass

from app.queries.teams.list_my_teams.model import TeamListItem
from app.queries.teams.list_my_teams.unit_of_work import ListMyTeamsUnitOfWork
from app.shared.actor import Actor


@dataclass(frozen=True)
class ListMyTeams:
    cursor: str
    limit: int


@dataclass(frozen=True)
class TeamPage:
    teams: list[TeamListItem]
    next_cursor: str


async def handle(cmd: ListMyTeams, actor: Actor, uow: ListMyTeamsUnitOfWork) -> TeamPage:
    """One page of the actor's teams and the cursor for the next page (`""` on the last).

    A person lists only their own teams, so there is nothing to authorize.
    """
    teams, next_cursor = await uow.my_teams.list_for_user(
        actor.user_id, limit=cmd.limit, cursor=cmd.cursor or None
    )
    return TeamPage(teams, next_cursor)
