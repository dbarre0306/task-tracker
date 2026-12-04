"""Work-in-progress limits: how many tasks a member may have in progress in an org at once."""

import uuid

from app.modules.tasks.domain.errors import WipLimitExceeded
from app.modules.tasks.domain.task import Task, TaskStatus


def assignee_starting_work(
    task: Task, status: TaskStatus, assignee_id: uuid.UUID | None
) -> uuid.UUID | None:
    """The person a change adds the task to the work in progress of, or None if it adds to no
    one's.

    A change ending with the task in progress, assigned to `assignee_id`, adds to that person's
    work unless the task was already in progress for them. Unassigned work counts for no one.
    """
    if status != TaskStatus.IN_PROGRESS or assignee_id is None:
        return None
    if task.status == TaskStatus.IN_PROGRESS and task.assignee_id == assignee_id:
        return None
    return assignee_id


def ensure_can_start_task(wip_limit: int, in_progress: int) -> None:
    """Refuse one more task in progress for someone who already has `in_progress` of them."""
    if in_progress >= wip_limit:
        raise WipLimitExceeded(wip_limit, in_progress)
