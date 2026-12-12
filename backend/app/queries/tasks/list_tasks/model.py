"""What the task list returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from typing import Literal, Protocol

from app.modules.tags.domain.tag import TagColor
from app.modules.tasks.domain.task import Priority, TaskStatus


class TaskSort(StrEnum):
    """The columns the table can be sorted by. `KEY` orders by the task number within a project."""

    KEY = "key"
    TITLE = "title"
    ASSIGNEE = "assignee"
    STATUS = "status"
    PRIORITY = "priority"
    DUE_DATE = "due_date"


class SortDirection(StrEnum):
    ASC = "asc"
    DESC = "desc"


UNASSIGNED: Literal["unassigned"] = "unassigned"


@dataclass(frozen=True)
class TaskFilter:
    """Which tasks the table shows; every field left empty lets all tasks through.

    `assignee` is a user's id, or `UNASSIGNED` for the tasks nobody is assigned to. `text` is
    matched, ignoring case, anywhere in the key or title (not the description). `tags`, when not
    empty, keeps the tasks that have any of them. `deleted` lists only the deleted tasks instead
    of the live ones.
    """

    status: TaskStatus | None = None
    priority: Priority | None = None
    assignee: uuid.UUID | Literal["unassigned"] | None = None
    text: str = ""
    deleted: bool = False
    tags: frozenset[uuid.UUID] = frozenset()


@dataclass(frozen=True)
class Assignee:
    """The user a task is assigned to: the id, and the name a screen shows."""

    id: uuid.UUID
    name: str


@dataclass(frozen=True)
class TaskTag:
    """A tag on the task, inactive ones included: what a chip needs."""

    id: uuid.UUID
    name: str
    color: TagColor
    is_active: bool


@dataclass(frozen=True)
class TaskListItem:
    """A task as a table row shows it, with its assignee already joined in."""

    id: uuid.UUID
    project_id: uuid.UUID
    number: int
    key: str
    title: str
    description: str
    status: TaskStatus
    priority: Priority
    reporter_id: uuid.UUID
    assignee: Assignee | None
    due_date: date | None
    deleted_at: datetime | None
    tags: tuple[TaskTag, ...] = ()
    """The task's tags by name, A to Z."""


class TaskListQuery(Protocol):
    async def list_for_project(
        self,
        project_id: uuid.UUID,
        *,
        filters: TaskFilter,
        sort: TaskSort,
        direction: SortDirection,
        limit: int,
    ) -> tuple[list[TaskListItem], bool]:
        """The first `limit` tasks of the project that pass `filters`, in that order.

        Only live tasks, or with `filters.deleted` only deleted ones (`deleted_at` says when).

        Title and assignee name sort case-insensitively; status and priority sort by their
        meaning (todo before done, low before urgent), not alphabetically. Tasks with no assignee
        or no due date come last in both directions. Ties break on the task number, so the order
        never wobbles. `assignee` is the user's id and full name, or None when unassigned.
        `tags` are each task's tags (inactive ones too) by name, loaded in one more query.
        Returns the tasks and whether more follow them.
        """
        ...
