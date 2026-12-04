import uuid
from enum import Enum
from typing import Any

from app.modules.tasks.domain.task import Priority, Task, TaskStatus

TASK_UPDATED = "task.updated"


def jsonable(value: object) -> object:
    """A field value as it reads in JSON: ids as strings, enums as their value."""
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, Enum):
        return value.value
    return value


def task_changes(changed: dict[str, tuple[object, object]]) -> dict[str, dict[str, object]]:
    """The changed fields as `{"before": {...}, "after": {...}}`, in JSON."""
    return {
        "before": {name: jsonable(before) for name, (before, _) in changed.items()},
        "after": {name: jsonable(after) for name, (_, after) in changed.items()},
    }


def task_moved_payload(task: Task, changed: dict[str, tuple[object, object]]) -> dict[str, Any]:
    """The JSON body of the "task updated" webhook a move sends: the task as it now is, and its
    status and position before and after."""
    return {
        "id": str(task.id),
        "key": task.key,
        "project_id": str(task.project_id),
        "number": task.number,
        "title": task.title,
        "description": task.description,
        "status": TaskStatus(task.status).value,
        "priority": Priority(task.priority).value,
        "reporter_id": str(task.reporter_id),
        "assignee_id": str(task.assignee_id) if task.assignee_id else None,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "position": task.position,
        "version": task.version,
        "changes": task_changes(changed),
    }
