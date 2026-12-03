import uuid
from typing import Protocol

from app.modules.tasks.domain.task import Task
from app.shared.domain.permissions import Role


class TaskRepository(Protocol):
    async def add(self, task: Task) -> None:
        """Persist the task."""
        ...

    async def get(self, task_id: uuid.UUID) -> Task | None:
        """The task with this id, or None if there is none (deleted tasks are not returned)."""
        ...

    async def save(self, task: Task) -> None:
        """Write the task's changes now, bumping its `version`.

        `TaskVersionConflict` if another transaction changed the task since it was read.
        """
        ...


class OrgRoles(Protocol):
    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> Role | None:
        """The user's role in the org, or None if they are not a member."""
        ...
