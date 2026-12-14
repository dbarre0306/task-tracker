import uuid
from dataclasses import dataclass
from datetime import date

from app.queries.dashboard.get_dashboard.model import (
    MyWork,
    OwnedTeams,
    Scope,
    roles_that_can,
)
from app.queries.dashboard.get_dashboard.unit_of_work import GetDashboardUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class GetDashboard:
    today: date
    team_id: uuid.UUID | None
    limit: int


@dataclass(frozen=True)
class Dashboard:
    mine: MyWork
    owned: OwnedTeams | None
    """None when the actor runs none of the teams in scope."""


async def handle(cmd: GetDashboard, actor: Actor, uow: GetDashboardUnitOfWork) -> Dashboard:
    """The actor's own open tasks across the teams they are in, and, for the teams among those
    they run (`TEAM_MANAGE`), everyone's overdue and pressing tasks and each member's load.

    Every team they are in is in scope, so no team is authorized unless the request narrows to
    one: then it must be theirs, and one that isn't is the same `NotFound` as one that doesn't
    exist.
    """
    if cmd.team_id is not None:
        await uow.authorize(actor, Action.TEAM_READ, team_id=cmd.team_id)
    scope = Scope(cmd.today, cmd.team_id, cmd.limit)
    mine = await uow.dashboard.my_work(actor.user_id, scope)
    owned = await uow.dashboard.owned_teams(
        actor.user_id, scope, roles_that_can(Action.TEAM_MANAGE)
    )
    return Dashboard(mine, owned)
