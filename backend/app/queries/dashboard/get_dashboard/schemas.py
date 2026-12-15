import uuid
from datetime import date

from pydantic import BaseModel, Field

from app.modules.tasks.domain.task import Priority, TaskStatus
from app.shared.http.rpc import OkResponse, RpcRequest


class DashboardGetRequest(RpcRequest):
    """The caller's `today` (their own calendar date, so "overdue" matches it), an optional
    `team_id` to look at one team only, and how many tasks each list sends (`limit`, 1-50,
    default 10)."""

    today: date
    team_id: uuid.UUID | None = None
    limit: int = Field(default=10, ge=1, le=50)


class DashboardTeamOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str


class DashboardProjectOut(BaseModel):
    key: str
    name: str


class DashboardAssigneeOut(BaseModel):
    id: uuid.UUID
    name: str


class DashboardTaskOut(BaseModel):
    id: uuid.UUID
    key: str
    title: str
    status: TaskStatus
    priority: Priority
    due_date: date | None
    project: DashboardProjectOut
    team: DashboardTeamOut
    assignee: DashboardAssigneeOut | None


class DashboardTaskListOut(BaseModel):
    tasks: list[DashboardTaskOut]
    """The first `limit`, most pressing first."""
    total: int
    """How many there are in all."""


class TeamWipOut(BaseModel):
    team: DashboardTeamOut
    in_progress: int
    wip_limit: int | None
    """None: no limit."""


class DueDayOut(BaseModel):
    day: date
    count: int


class MyWorkOut(BaseModel):
    """The caller's open tasks; only `in_progress` may repeat a task of the due lists."""

    overdue: DashboardTaskListOut
    due_soon: DashboardTaskListOut
    """Due today or in the next six days."""
    in_progress: DashboardTaskListOut
    """Every task in progress, due soon or overdue ones included."""
    up_next: DashboardTaskListOut
    """To do and due later or never, urgent first."""
    wip: list[TeamWipOut]
    """In progress against the caller's WIP limit, per team."""
    due_days: list[DueDayOut]
    """Days of the next 14 (today first) with something due, and how many."""


class MemberLoadOut(BaseModel):
    team: DashboardTeamOut
    user: DashboardAssigneeOut
    open: int
    in_progress: int
    overdue: int
    wip_limit: int | None
    is_active: bool
    """False for a deactivated account, listed only while it still has open tasks."""


class UnassignedLoadOut(BaseModel):
    """A team's open tasks with no assignee."""

    team: DashboardTeamOut
    open: int
    in_progress: int
    overdue: int


class OwnedTeamsOut(BaseModel):
    """Everyone's open tasks in the teams the caller is an owner of."""

    teams: list[DashboardTeamOut]
    overdue: DashboardTaskListOut
    pressing: DashboardTaskListOut
    """Urgent and high priority, unassigned first."""
    workload: list[MemberLoadOut]
    """Each member of each of those teams: active ones the busiest first within a team, then
    inactive ones who still have open tasks there."""
    unassigned: list[UnassignedLoadOut]
    """Per team with any, its open tasks that nobody is assigned."""


class DashboardGetResponse(OkResponse):
    mine: MyWorkOut
    owned: OwnedTeamsOut | None
    """Left out (null) when the caller owns none of the teams looked at."""
