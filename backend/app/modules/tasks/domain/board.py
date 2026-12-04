"""The task board: one column per status, each an ordered list of tasks."""

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.modules.tasks.domain.task import TaskStatus


@dataclass(frozen=True)
class Slot:
    """Where a task sits in its column as stored: its position (0 at the top)."""

    task_id: uuid.UUID
    position: int


Columns = Mapping[TaskStatus, Sequence[Slot]]


def move_on_board(
    columns: Columns, task_id: uuid.UUID, source: TaskStatus, target: TaskStatus, index: int
) -> dict[uuid.UUID, int]:
    """The new position of every task in the given columns after moving one of them.

    `columns` holds the source and target columns, each in board order. The task leaves `source`
    and is inserted in `target` at `index`, clamped to the column (so a large index means the
    bottom); every other task keeps its order. Each column comes out numbered 0, 1, 2, ... with no
    gaps or ties, whatever gaps (from deletions) or ties it had before.
    """
    reordered = {status: [s.task_id for s in slots] for status, slots in columns.items()}
    reordered[source].remove(task_id)
    column = reordered[target]
    column.insert(max(0, min(index, len(column))), task_id)
    return {tid: i for ids in reordered.values() for i, tid in enumerate(ids)}


def repositioned(columns: Columns, positions: Mapping[uuid.UUID, int]) -> dict[uuid.UUID, int]:
    """The tasks whose new position differs from their stored one, with their new position."""
    return {
        slot.task_id: positions[slot.task_id]
        for slots in columns.values()
        for slot in slots
        if positions[slot.task_id] != slot.position
    }
