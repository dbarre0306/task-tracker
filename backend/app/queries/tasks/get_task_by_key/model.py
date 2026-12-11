"""What opening a task by its key returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from datetime import date
from typing import Protocol

from app.modules.tags.domain.tag import TagColor
from app.modules.tasks.domain.task import Priority, TaskStatus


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
class TaskDetail:
    """A task with all its details and its assignee already joined in."""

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
    version: int
    tags: tuple[TaskTag, ...] = ()
    """The task's tags by name, A to Z."""


class TaskDetailQuery(Protocol):
    async def get_by_number(self, project_id: uuid.UUID, number: int) -> TaskDetail | None:
        """The project's task with this number, or None if there is none that is not deleted.

        `assignee` is the user's id and full name, or None when the task is unassigned. `tags`
        are its tags (inactive ones too) by name.
        """
        ...
