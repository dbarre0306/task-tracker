import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import TypeGuard

from app.modules.tasks.domain.errors import TaskVersionConflict
from app.modules.tasks.domain.task import UNSET, Task, TaskEdits, TaskStatus, Unset
from app.modules.tasks.features.update_task.events import (
    TASK_UPDATED,
    task_changes,
    task_snapshot,
    task_updated_payload,
)
from app.modules.tasks.features.update_task.unit_of_work import UpdateTaskUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import DomainValidationError, NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class UpdateTask:
    task_id: uuid.UUID
    version: int
    """The version of the task the caller read and edited."""
    edits: TaskEdits
    now: datetime


async def handle(cmd: UpdateTask, actor: Actor, uow: UpdateTaskUnitOfWork) -> Task:
    """Change the given fields of the task, unless someone changed it since the caller read it.

    The actor must be allowed to write tasks in the task's org. A missing or deleted task, one in a
    deleted project and one in an org the actor is not in all give the same `NotFound`, so ids
    don't leak existence. An edit based on an older `version` than the task's is refused with
    `TaskVersionConflict` carrying the task as it now is, so the caller can show what changed.
    A new assignee must be a contributor or owner of the org. A new status puts the task at the
    bottom of that board column and stamps when the task was finished (or clears it). When
    something really changes, the task's version goes up, the before/after values are audited and
    a "task updated" event is queued for the org's webhooks; an edit that changes nothing does
    none of that.
    """
    task = await uow.tasks.get(cmd.task_id)
    project = await uow.find_project(task.project_id) if task is not None else None
    if task is None or project is None:
        raise NotFound("organization")
    await uow.authorize(actor, Action.TASK_WRITE, org_id=project.org_id)
    ensure_unchanged_since_read(task, cmd.version)
    if is_new_assignee(cmd.edits.assignee_id, task):
        await validate_assignee(uow, cmd.edits.assignee_id, project.org_id)
    # Read before editing: a query flushes pending changes, and the save must be what writes.
    bottom = await bottom_of_new_column(uow, task, cmd.edits.status)
    changed = task.edit(cmd.edits)
    if not changed:
        return task
    if bottom is not None:
        task.position = bottom
        task.stamp_finished(cmd.now)
    await uow.tasks.save(task)
    await record_task_updated(uow, actor, project.org_id, task, changed)
    await uow.enqueue_event(project.org_id, TASK_UPDATED, task_updated_payload(task, changed))
    return task


async def bottom_of_new_column(
    uow: UpdateTaskUnitOfWork, task: Task, status: TaskStatus | Unset
) -> int | None:
    """The position at the bottom of the board column the edit moves the task to, or None when
    the edit keeps its status.

    The project's lock keeps anyone else from adding to the column until the edit commits. The
    gap the task leaves in its old column is harmless: the board orders by position, and the next
    move there renumbers the column.
    """
    if status is UNSET or status == task.status:
        return None
    await uow.lock_project(task.project_id)
    return await uow.tasks.next_position(task.project_id, status)


def ensure_unchanged_since_read(task: Task, seen_version: int) -> None:
    """Refuse a stale edit, sending back the task as it now is."""
    try:
        task.ensure_version(seen_version)
    except TaskVersionConflict as exc:
        exc.details = {"task": task_snapshot(task)}
        raise


def is_new_assignee(
    assignee_id: uuid.UUID | None | Unset, task: Task
) -> TypeGuard[uuid.UUID | None]:
    """True when the edit sets an assignee other than the task's current one.

    Keeping the current assignee is never checked, even one who has since become a viewer.
    """
    return assignee_id is not UNSET and assignee_id != task.assignee_id


async def validate_assignee(
    uow: UpdateTaskUnitOfWork, user_id: uuid.UUID | None, org_id: uuid.UUID
) -> None:
    """Refuse an assignee who is not a contributor or owner of the org, so nothing changes."""
    if await is_unassignable(uow, user_id, org_id):
        raise DomainValidationError(
            "invalid_assignee", "The assignee must be a contributor or owner of this organization."
        )


async def is_unassignable(
    uow: UpdateTaskUnitOfWork, user_id: uuid.UUID | None, org_id: uuid.UUID
) -> bool:
    """True when a user is named who is not in the org or whose role can't work on tasks.

    Naming no user is fine: the task is simply unassigned.
    """
    if user_id is None:
        return False
    role = await uow.org_roles.get(user_id, org_id)
    return role is None or not role.can(Action.TASK_WRITE)


async def record_task_updated(
    uow: UpdateTaskUnitOfWork,
    actor: Actor,
    org_id: uuid.UUID,
    task: Task,
    changed: dict[str, tuple[object, object]],
) -> None:
    """Audit that the actor changed these fields of the task, with their old and new values."""
    await uow.record_entry(
        org_id=org_id,
        actor_id=actor.user_id,
        action="task.updated",
        entity_type="task",
        entity_id=task.id,
        changes={"key": task.key, **task_changes(changed)},
    )
