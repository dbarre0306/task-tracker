import uuid
from typing import Any

from app.modules.tasks.domain.task import Priority, Task, TaskStatus

TASK_UPDATED = "task.updated"


def sorted_ids(ids: frozenset[uuid.UUID]) -> list[str]:
    """Tag ids as JSON, in a fixed order so equal sets read the same."""
    return sorted(str(i) for i in ids)


def tag_changes(before: frozenset[uuid.UUID], after: frozenset[uuid.UUID]) -> dict[str, Any]:
    """The change of tags as `{"before": {"tag_ids": [...]}, "after": {"tag_ids": [...]}}`."""
    return {"before": {"tag_ids": sorted_ids(before)}, "after": {"tag_ids": sorted_ids(after)}}


def task_snapshot(task: Task, tag_ids: frozenset[uuid.UUID]) -> dict[str, Any]:
    """The task's details as JSON, `version` and `tag_ids` included."""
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
        "tag_ids": sorted_ids(tag_ids),
        "version": task.version,
    }


def task_updated_payload(
    task: Task, before: frozenset[uuid.UUID], after: frozenset[uuid.UUID]
) -> dict[str, Any]:
    """The JSON body of a "task updated" webhook: the task as it now is, and its tag change."""
    return {**task_snapshot(task, after), "changes": tag_changes(before, after)}
