"""What the board shows, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from datetime import date
from typing import Protocol

from app.modules.tasks.domain.task import Priority, TaskStatus

BOARD_LIMIT = 1000
"""The most tasks a board shows; a project with more says so rather than send them all."""


@dataclass(frozen=True)
class Assignee:
    """The user a task is assigned to: the id, and the name a card shows."""

    id: uuid.UUID
    name: str


@dataclass(frozen=True)
class BoardCard:
    """A task as a board card shows it, with its place on the board."""

    id: uuid.UUID
    number: int
    key: str
    title: str
    status: TaskStatus
    priority: Priority
    position: int
    assignee: Assignee | None
    due_date: date | None


class BoardQuery(Protocol):
    async def cards(self, project_id: uuid.UUID, limit: int) -> tuple[list[BoardCard], bool]:
        """The project's first `limit` live tasks in board order, and whether more follow.

        Board order is by status (todo, in progress, done, cancelled), then position (0 at the
        top of the column), then number, so a column reads top to bottom and ties never wobble.
        """
        ...
