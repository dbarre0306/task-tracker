import uuid
from datetime import date
from enum import Enum
from typing import Any

from app.modules.tasks.domain.task import Priority, Task, TaskStatus

TASK_UPDATED = "task.updated"


def jsonable(value: object) -> object:
    """A field value as it reads in JSON: ids and dates as strings, enums as their value."""
    if isinstance(value, uuid.UUID | date):
        return str(value)
    if isinstance(value, Enum):
        return value.value
    return value


def task_snapshot(task: Task) -> dict[str, Any]:
    """The task's details as JSON, `version` included."""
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
        "version": task.version,
    }


def task_changes(changed: dict[str, tuple[object, object]]) -> dict[str, dict[str, object]]:
    """The changed fields as `{"before": {...}, "after": {...}}`, in JSON."""
    return {
        "before": {name: jsonable(before) for name, (before, _) in changed.items()},
        "after": {name: jsonable(after) for name, (_, after) in changed.items()},
    }


def task_updated_payload(task: Task, changed: dict[str, tuple[object, object]]) -> dict[str, Any]:
    """The JSON body of a "task updated" webhook: the task as it now is, and what changed."""
    return {**task_snapshot(task), "changes": task_changes(changed)}
