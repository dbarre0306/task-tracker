import uuid
from typing import Protocol

from app.modules.tasks.domain.task import Task


class TaskRepository(Protocol):
    async def next_number(self, project_id: uuid.UUID) -> int:
        """The number the project's next task takes: one more than its highest so far."""
        ...

    async def add(self, task: Task) -> None:
        """Persist the task."""
        ...
