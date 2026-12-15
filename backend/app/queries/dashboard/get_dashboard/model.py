"""What the dashboard shows and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Protocol

from app.modules.tasks.domain.task import Priority, TaskStatus
from app.shared.domain.permissions import Action, Role

DUE_SOON_DAYS = 7
""""Due this week": today and the six days after it."""

STRIP_DAYS = 14
"""How far ahead the due-date strip looks, today included."""

PRESSING_PRIORITIES = frozenset({Priority.URGENT, Priority.HIGH})
"""The priorities an owner's "Urgent and high priority" list gathers."""

OPEN_STATUSES = frozenset(s for s in TaskStatus if not s.is_finished)


def roles_that_can(action: Action) -> frozenset[Role]:
    """The roles allowed `action`: the owner sections cover the teams where the user has one."""
    return frozenset(role for role in Role if role.can(action))


@dataclass(frozen=True)
class Scope:
    """Which tasks the dashboard looks at, and the day it is for the person looking."""

    today: date
    """The caller's own date (sent by the browser), so "overdue" matches their calendar."""
    team_id: uuid.UUID | None
    """Only this team (one the user is in); None for every team they are in."""
    limit: int
    """How many tasks each list sends; its `total` counts them all."""

    @property
    def due_soon_until(self) -> date:
        """The last day that counts as "due this week"."""
        return self.today + timedelta(days=DUE_SOON_DAYS - 1)

    @property
    def strip_until(self) -> date:
        """The last day on the due-date strip."""
        return self.today + timedelta(days=STRIP_DAYS - 1)


@dataclass(frozen=True)
class DashboardTask:
    id: uuid.UUID
    key: str
    title: str
    status: TaskStatus
    priority: Priority
    due_date: date | None
    project_key: str
    project_name: str
    team_id: uuid.UUID
    team_name: str
    team_slug: str
    assignee_id: uuid.UUID | None
    assignee_name: str | None


@dataclass(frozen=True)
class TaskList:
    tasks: list[DashboardTask]
    """The first `limit`, most pressing first."""
    total: int
    """How many there are in all."""


@dataclass(frozen=True)
class TeamWip:
    """The user's work in progress in one team, against their limit there."""

    team_id: uuid.UUID
    team_name: str
    team_slug: str
    in_progress: int
    wip_limit: int | None
    """None: no limit."""


@dataclass(frozen=True)
class DueDay:
    """How many of the user's open tasks are due on one day of the strip."""

    day: date
    count: int


@dataclass(frozen=True)
class MyWork:
    """The user's own open tasks. An in-progress task due this week or earlier is in both its due
    list and `in_progress`; otherwise the lists don't overlap."""

    overdue: TaskList
    due_soon: TaskList
    """Due today or in the next six days."""
    in_progress: TaskList
    """Every task in progress, whatever its due date (so also in a list above when due soon)."""
    up_next: TaskList
    """To do, and not due this week or earlier."""
    wip: list[TeamWip]
    due_days: list[DueDay]
    """Days of the strip with at least one task due, in date order."""


@dataclass(frozen=True)
class TeamRef:
    id: uuid.UUID
    name: str
    slug: str


@dataclass(frozen=True)
class MemberLoad:
    """One member's open tasks in one team. An inactive member is listed only while they still
    have open tasks there, so the owner knows to hand those on."""

    team_id: uuid.UUID
    team_name: str
    team_slug: str
    user_id: uuid.UUID
    name: str
    open: int
    in_progress: int
    overdue: int
    wip_limit: int | None
    is_active: bool = True


@dataclass(frozen=True)
class UnassignedLoad:
    """A team's open tasks with no assignee: the work waiting to be handed out."""

    team_id: uuid.UUID
    team_name: str
    team_slug: str
    open: int
    in_progress: int
    overdue: int


@dataclass(frozen=True)
class OwnedTeams:
    """Every member's open tasks in the teams the user runs."""

    teams: list[TeamRef]
    overdue: TaskList
    pressing: TaskList
    """Urgent and high priority, unassigned ones first."""
    workload: list[MemberLoad]
    unassigned: list[UnassignedLoad]
    """One per team that has open tasks with no assignee, in team order."""


class DashboardQuery(Protocol):
    async def my_work(self, user_id: uuid.UUID, scope: Scope) -> MyWork:
        """The user's open tasks in live projects of the teams in `scope` they are in."""
        ...

    async def owned_teams(
        self, user_id: uuid.UUID, scope: Scope, roles: frozenset[Role]
    ) -> OwnedTeams | None:
        """Everyone's open tasks in the teams in `scope` where the user has one of `roles`;
        None when there are none."""
        ...
