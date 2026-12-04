"""The task board: one column per status.

The open columns (to do, in progress) are ordered by hand: each task has a position, set by
dragging it. Done and cancelled are a record, not a plan: their tasks have no position and show
the latest finished first.
"""

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.modules.tasks.domain.task import TaskStatus, is_ordered_by_hand


@dataclass(frozen=True)
class Slot:
    """Where a task sits in its column as stored: its position (0 at the top)."""

    task_id: uuid.UUID
    position: int


Columns = Mapping[TaskStatus, Sequence[Slot]]


def columns_to_renumber(source: TaskStatus, target: TaskStatus) -> set[TaskStatus]:
    """The columns a move from `source` to `target` reorders: those of the two ordered by hand."""
    return {status for status in (source, target) if is_ordered_by_hand(status)}


FINISHED_SHOWN_FOR = timedelta(days=14)
"""How long a done or cancelled task stays on the board; older ones are only in the list."""


def finished_since(now: datetime) -> datetime:
    """The oldest finish time still on the board: finished tasks before it have left it.

    A column is its open tasks plus those finished since then, so what the board shows, and what
    a move locks and renumbers, stays bounded however many tasks a project finishes.
    """
    return now - FINISHED_SHOWN_FOR


def move_on_board(
    columns: Columns, task_id: uuid.UUID, source: TaskStatus, target: TaskStatus, index: int
) -> dict[uuid.UUID, int]:
    """The new position of every task in the given columns after moving one of them.

    `columns` holds the source and target columns that are ordered by hand (see
    `columns_to_renumber`), each in board order. The task leaves `source` if it is there, and is
    inserted in `target` at `index`, clamped to the column (so a large index means the bottom),
    if `target` is there; a done or cancelled column is not, so the task gets no position in it.
    Every other task keeps its order. Each column comes out numbered 0, 1, 2, ... with no gaps or
    ties, whatever gaps (from deletions) or ties it had before.
    """
    reordered = {status: [s.task_id for s in slots] for status, slots in columns.items()}
    if task_id in reordered.get(source, []):
        reordered[source].remove(task_id)
    if target in reordered:
        column = reordered[target]
        column.insert(max(0, min(index, len(column))), task_id)
    return {tid: i for ids in reordered.values() for i, tid in enumerate(ids)}


def repositioned(columns: Columns, positions: Mapping[uuid.UUID, int]) -> dict[uuid.UUID, int]:
    """The tasks whose new position differs from their stored one, with their new position.

    A task with no new position (moved to done or cancelled) is left out.
    """
    return {
        slot.task_id: positions[slot.task_id]
        for slots in columns.values()
        for slot in slots
        if slot.task_id in positions and positions[slot.task_id] != slot.position
    }
