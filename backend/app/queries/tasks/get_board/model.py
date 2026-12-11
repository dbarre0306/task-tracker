"""What the board shows, free of HTTP and SQL."""

import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from app.modules.tags.domain.tag import TagColor
from app.modules.tasks.domain.task import Priority, TaskStatus


@dataclass(frozen=True)
class Assignee:
    """The user a task is assigned to: the id, and the name a card shows."""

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
class BoardCard:
    """A task as a board card shows it, with its place on the board."""

    id: uuid.UUID
    number: int
    key: str
    title: str
    status: TaskStatus
    priority: Priority
    position: int | None
    """0 at the top of an open column; None in done and cancelled, ordered by `finished_at`."""
    finished_at: datetime | None
    assignee: Assignee | None
    due_date: date | None
    tags: tuple[TaskTag, ...] = ()
    """The task's tags by name, A to Z."""


@dataclass(frozen=True)
class ColumnCount:
    """How many tasks a column has (`total`, all of them, not just the cards sent) and, for done
    and cancelled, how many finished too long ago to be on the board (`older`)."""

    status: TaskStatus
    total: int
    older: int


class BoardQuery(Protocol):
    async def cards(
        self,
        project_id: uuid.UUID,
        limits: Mapping[TaskStatus, int],
        finished_since: datetime,
    ) -> list[BoardCard]:
        """The top `limits[status]` cards of each column of the project's board, in board order.

        A column is the project's live tasks with that status that are open or were finished
        since `finished_since`. Board order is by status (todo, in progress, done, cancelled),
        then, in an open column, position (0 at the top), and in done and cancelled, finish time
        (latest first); then number, so a column reads top to bottom and ties never wobble.
        Each card has its tags (inactive ones too) by name, loaded in one more query.
        """
        ...

    async def counts(
        self, project_id: uuid.UUID, finished_since: datetime
    ) -> dict[TaskStatus, ColumnCount]:
        """Every status's count of live tasks on the board, and of finished ones that have left
        it (finished before `finished_since`); a status with no tasks counts zero."""
        ...
