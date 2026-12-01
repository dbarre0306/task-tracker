from datetime import datetime
from typing import Any

from app.modules.tasks.domain.task import Task

TASK_DELETED = "task.deleted"


def task_deleted_payload(task: Task, deleted_at: datetime) -> dict[str, Any]:
    """The JSON body of a "task deleted" webhook: which task went, and when."""
    return {
        "id": str(task.id),
        "key": task.key,
        "project_id": str(task.project_id),
        "deleted_at": deleted_at.isoformat(),
    }
