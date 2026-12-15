import uuid
from collections.abc import Collection, Mapping
from typing import Protocol

from app.modules.tasks.domain.board import Slot
from app.modules.tasks.domain.task import Task, TaskStatus


class TaskRepository(Protocol):
    async def add(self, task: Task) -> None:
        """Persist the task."""
        ...

    async def get(self, task_id: uuid.UUID) -> Task | None:
        """The task with this id, or None if there is none (deleted tasks are not returned)."""
        ...

    async def lock(self, task_id: uuid.UUID) -> Task | None:
        """Like `get`, but no one else can lock or write the task until this transaction ends.

        The task is reloaded, so what the caller reads is current, not what it saw earlier.
        Lock order: take the project's lock first (project → membership → tasks).
        """
        ...

    async def lock_columns(
        self, project_id: uuid.UUID, statuses: Collection[TaskStatus]
    ) -> dict[TaskStatus, list[Slot]]:
        """The project's live tasks with these statuses, each column in board order (position,
        then number), locked until this transaction ends.

        For the columns ordered by hand (to do, in progress) only: done and cancelled have no
        positions to keep. Every status asked for is a key, an empty column an empty list. Rows
        are locked in id order, so two callers locking overlapping columns never deadlock. A
        column lock can't hold back a task that is not in it yet, so callers that reorder take
        the project's lock first (project → membership → tasks).
        """
        ...

    async def set_positions(self, positions: Mapping[uuid.UUID, int]) -> None:
        """Store these board positions now, leaving each task's `version` alone.

        Reordering a column only shifts its neighbours, which is not an edit of theirs, so it
        must not turn someone's open edit of one of them into a version conflict.
        """
        ...

    async def next_position(self, project_id: uuid.UUID, status: TaskStatus) -> int:
        """The position just below the bottom of the project's `status` column (0 if empty), a
        column ordered by hand.

        Call while holding the project's lock, so no one else adds to the column meanwhile.
        """
        ...

    async def reload(self, task_id: uuid.UUID) -> Task | None:
        """Like `get`, but read again from the database, so the task is current rather than what
        this transaction saw earlier."""
        ...

    async def count_in_progress(
        self, assignee_id: uuid.UUID, project_ids: Collection[uuid.UUID]
    ) -> int:
        """How many live tasks in these projects are in progress and assigned to the person.

        To check a WIP limit, call while holding the person's membership lock (project →
        membership → tasks), so no one else puts a task in progress for them meanwhile.
        """
        ...

    async def lock_open_assigned_to(
        self, assignee_id: uuid.UUID, project_ids: Collection[uuid.UUID]
    ) -> list[Task]:
        """The person's live open (to-do and in-progress) tasks in these projects, locked until
        this transaction ends, in id order so two callers never deadlock.

        For taking someone off their work: call holding their membership lock (membership →
        tasks), so no one assigns them a task meanwhile. The tasks are reloaded, so they are
        current.
        """
        ...

    async def tag_ids(self, task_id: uuid.UUID) -> frozenset[uuid.UUID]:
        """The ids of the task's tags."""
        ...

    async def replace_tags(self, task_id: uuid.UUID, tag_ids: frozenset[uuid.UUID]) -> None:
        """Make `tag_ids` the task's whole set of tags. Call holding the task's lock."""
        ...

    async def save(self, task: Task) -> None:
        """Write the task's changes now, bumping its `version`.

        `TaskVersionConflict` if another transaction changed the task since it was read.
        """
        ...
