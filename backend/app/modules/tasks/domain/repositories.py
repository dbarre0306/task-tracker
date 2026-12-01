import uuid
from typing import Protocol

from app.modules.tasks.domain.task import Task


class TaskRepository(Protocol):
    async def add(self, task: Task) -> None:
        """Persist the task."""
        ...

    async def get(self, task_id: uuid.UUID) -> Task | None:
        """The task with this id, or None if there is none (deleted tasks are not returned)."""
        ...
