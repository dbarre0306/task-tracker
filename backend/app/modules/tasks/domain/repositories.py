from typing import Protocol

from app.modules.tasks.domain.task import Task


class TaskRepository(Protocol):
    async def add(self, task: Task) -> None:
        """Persist the task."""
        ...
