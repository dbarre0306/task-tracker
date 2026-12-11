import uuid
from dataclasses import dataclass, fields
from datetime import date, datetime
from enum import Enum, StrEnum
from typing import Final

from app.modules.tasks.domain.errors import TaskVersionConflict


class TaskStatus(StrEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELLED = "cancelled"

    @property
    def is_finished(self) -> bool:
        """Done or cancelled: no more work will happen on the task."""
        return self in (TaskStatus.DONE, TaskStatus.CANCELLED)


def is_ordered_by_hand(status: TaskStatus) -> bool:
    """True for a board column whose tasks keep the position they were dragged to (the open
    ones); done and cancelled order by finish time instead, latest first."""
    return not status.is_finished


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class Task:
    def __init__(
        self,
        project_id: uuid.UUID,
        project_key: str,
        number: int,
        title: str,
        reporter_id: uuid.UUID,
        status: TaskStatus = TaskStatus.TODO,
        priority: Priority = Priority.MEDIUM,
        description: str = "",
        assignee_id: uuid.UUID | None = None,
        due_date: date | None = None,
        id: uuid.UUID | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
        version: int = 1,
        position: int | None = 0,
        finished_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.project_id = project_id
        self.number = number
        self.key = f"{project_key}-{number}"
        self.title = title
        self.description = description
        self.status = status
        self.priority = priority
        self.reporter_id = reporter_id
        self.assignee_id = assignee_id
        self.due_date = due_date
        # Its place in its status column on the board, 0 at the top; None when done or
        # cancelled, columns ordered by finish time instead.
        self.position = position if is_ordered_by_hand(TaskStatus(status)) else None
        # When it was last done or cancelled; None while it is open.
        self.finished_at = finished_at
        self.created_at = created_at
        self.updated_at = updated_at
        self.deleted_at: datetime | None = None
        # Bumped by the database mapping on every write (optimistic locking).
        self.version = version

    def touch(self, now: datetime) -> None:
        """Note a change kept outside the task's own row (its tags), so the task is written too:
        that bumps its version and tells open copies they are out of date."""
        self.updated_at = now

    def ensure_version(self, seen_version: int) -> None:
        """Refuse an edit made from an older copy than this one: someone changed it since."""
        if seen_version != self.version:
            raise TaskVersionConflict()

    def edit(self, edits: "TaskEdits") -> dict[str, tuple[object, object]]:
        """Apply the given fields; return each field that really changed as (before, after)."""
        changed: dict[str, tuple[object, object]] = {}
        for name, value in edits.given().items():
            before = getattr(self, name)
            if before != value:
                setattr(self, name, value)
                changed[name] = (before, value)
        return changed

    def move(self, status: TaskStatus, position: int | None) -> dict[str, tuple[object, object]]:
        """Put the task at `position` in the `status` column (None for done or cancelled, which
        have no positions); return what changed as (before, after)."""
        changed: dict[str, tuple[object, object]] = {}
        for name, value in (("status", status), ("position", position)):
            before = getattr(self, name)
            if before != value:
                setattr(self, name, value)
                changed[name] = (before, value)
        return changed

    def stamp_finished(self, now: datetime) -> None:
        """Record when the task was finished, after its status changed: `now` if it is done or
        cancelled, None if it is open again."""
        self.finished_at = now if TaskStatus(self.status).is_finished else None


class Unset(Enum):
    """Marks a field an edit leaves alone, as opposed to setting it to None."""

    UNSET = "unset"


UNSET: Final = Unset.UNSET


@dataclass(frozen=True)
class TaskEdits:
    """The fields an edit sets; the ones left `UNSET` keep their value."""

    title: str | Unset = UNSET
    description: str | Unset = UNSET
    status: TaskStatus | Unset = UNSET
    priority: Priority | Unset = UNSET
    assignee_id: uuid.UUID | None | Unset = UNSET
    due_date: date | None | Unset = UNSET

    def given(self) -> dict[str, object]:
        """The fields this edit sets, by name."""
        values = {f.name: getattr(self, f.name) for f in fields(self)}
        return {name: value for name, value in values.items() if value is not UNSET}
