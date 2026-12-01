from typing import Any

from app.modules.tasks.domain.task import Task

TASK_CREATED = "task.created"


def task_created_payload(task: Task) -> dict[str, Any]:
    """The JSON body of a "task created" webhook: the new task's details."""
    return {
        "id": str(task.id),
        "key": task.key,
        "project_id": str(task.project_id),
        "title": task.title,
        "description": task.description,
        "status": task.status.value,
        "priority": task.priority.value,
        "reporter_id": str(task.reporter_id),
        "assignee_id": str(task.assignee_id) if task.assignee_id else None,
        "due_date": task.due_date.isoformat() if task.due_date else None,
    }
