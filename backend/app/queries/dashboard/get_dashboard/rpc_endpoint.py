from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.dashboard.get_dashboard import handler
from app.queries.dashboard.get_dashboard.model import (
    DashboardTask,
    MemberLoad,
    MyWork,
    OwnedTeams,
    TaskList,
    TeamWip,
    UnassignedLoad,
)
from app.queries.dashboard.get_dashboard.schemas import (
    DashboardAssigneeOut,
    DashboardGetRequest,
    DashboardGetResponse,
    DashboardProjectOut,
    DashboardTaskListOut,
    DashboardTaskOut,
    DashboardTeamOut,
    DueDayOut,
    MemberLoadOut,
    MyWorkOut,
    OwnedTeamsOut,
    TeamWipOut,
    UnassignedLoadOut,
)
from app.queries.dashboard.get_dashboard.unit_of_work import GetDashboardUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "dashboard.get", response_model=DashboardGetResponse)
async def dashboard_get(
    params: Annotated[DashboardGetRequest, Query()],
    uow: GetDashboardUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> DashboardGetResponse:
    cmd = handler.GetDashboard(params.today, params.team_id, params.limit)
    dashboard = await handler.handle(cmd, actor, uow)
    return DashboardGetResponse(
        mine=_my_work(dashboard.mine),
        owned=_owned(dashboard.owned) if dashboard.owned is not None else None,
    )


def _task(t: DashboardTask) -> DashboardTaskOut:
    assignee = None
    if t.assignee_id is not None and t.assignee_name is not None:
        assignee = DashboardAssigneeOut(id=t.assignee_id, name=t.assignee_name)
    return DashboardTaskOut(
        id=t.id,
        key=t.key,
        title=t.title,
        status=t.status,
        priority=t.priority,
        due_date=t.due_date,
        project=DashboardProjectOut(key=t.project_key, name=t.project_name),
        team=DashboardTeamOut(id=t.team_id, name=t.team_name, slug=t.team_slug),
        assignee=assignee,
    )


def _list(found: TaskList) -> DashboardTaskListOut:
    return DashboardTaskListOut(tasks=[_task(t) for t in found.tasks], total=found.total)


def _wip(w: TeamWip) -> TeamWipOut:
    team = DashboardTeamOut(id=w.team_id, name=w.team_name, slug=w.team_slug)
    return TeamWipOut(team=team, in_progress=w.in_progress, wip_limit=w.wip_limit)


def _my_work(mine: MyWork) -> MyWorkOut:
    return MyWorkOut(
        overdue=_list(mine.overdue),
        due_soon=_list(mine.due_soon),
        in_progress=_list(mine.in_progress),
        up_next=_list(mine.up_next),
        wip=[_wip(w) for w in mine.wip],
        due_days=[DueDayOut(day=d.day, count=d.count) for d in mine.due_days],
    )


def _load(m: MemberLoad) -> MemberLoadOut:
    return MemberLoadOut(
        team=DashboardTeamOut(id=m.team_id, name=m.team_name, slug=m.team_slug),
        user=DashboardAssigneeOut(id=m.user_id, name=m.name),
        open=m.open,
        in_progress=m.in_progress,
        overdue=m.overdue,
        wip_limit=m.wip_limit,
        is_active=m.is_active,
    )


def _unassigned(u: UnassignedLoad) -> UnassignedLoadOut:
    return UnassignedLoadOut(
        team=DashboardTeamOut(id=u.team_id, name=u.team_name, slug=u.team_slug),
        open=u.open,
        in_progress=u.in_progress,
        overdue=u.overdue,
    )


def _owned(owned: OwnedTeams) -> OwnedTeamsOut:
    return OwnedTeamsOut(
        teams=[DashboardTeamOut(id=o.id, name=o.name, slug=o.slug) for o in owned.teams],
        overdue=_list(owned.overdue),
        pressing=_list(owned.pressing),
        workload=[_load(m) for m in owned.workload],
        unassigned=[_unassigned(u) for u in owned.unassigned],
    )
