import uuid
from typing import Any

from app.modules.tasks.domain.task import Priority, Task, TaskStatus

TASK_UPDATED = "task.updated"


def task_unassigned_changes(previous_assignee_id: uuid.UUID) -> dict[str, dict[str, object]]:
    """The one field that changed, as `{"before": {...}, "after": {...}}`, in JSON."""
    return {
        "before": {"assignee_id": str(previous_assignee_id)},
        "after": {"assignee_id": None},
    }


def task_unassigned_payload(task: Task, previous_assignee_id: uuid.UUID) -> dict[str, Any]:
    """The JSON body of the "task updated" webhook sent when the task loses its assignee: the
    task as it now is, and the assignee before and after."""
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
        "assignee_id": None,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "version": task.version,
        "changes": task_unassigned_changes(previous_assignee_id),
    }
