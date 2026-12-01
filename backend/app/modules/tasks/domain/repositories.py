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

    async def get_by_number(self, project_id: uuid.UUID, number: int) -> Task | None:
        """The project's task with this number, if there is one that is not deleted."""
        ...

    async def list_for_project(
        self, project_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[Task], str]:
        """One page of the project's tasks that are not deleted, newest first.

        Numbers are unique within a project and only grow, so ordering by number is a steady
        order that never ties. Returns the page and an opaque cursor for the next one, `""` on
        the last page.
        """
        ...
