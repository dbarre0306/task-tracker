"""What the task list returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from datetime import date
from typing import Protocol

from app.modules.tasks.domain.task import Priority, TaskStatus


@dataclass(frozen=True)
class Assignee:
    """The user a task is assigned to: the id, and the name a table row shows."""

    id: uuid.UUID
    name: str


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


class TaskListQuery(Protocol):
    async def list_for_project(
        self, project_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[TaskListItem], str]:
        """One page of the project's tasks that are not deleted, newest first.

        Numbers are unique within a project and only grow, so ordering by number is a steady
        order that never ties. `assignee` is the user's id and full name, or None when the task is
        unassigned. Returns the page and an opaque cursor for the next one, `""` on the last
        page.
        """
        ...
