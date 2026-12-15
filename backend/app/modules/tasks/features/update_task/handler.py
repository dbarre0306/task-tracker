import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import TypeGuard

from app.modules.tasks.domain.errors import TaskVersionConflict
from app.modules.tasks.domain.task import (
    UNSET,
    Task,
    TaskEdits,
    TaskStatus,
    Unset,
    is_ordered_by_hand,
)
from app.modules.tasks.domain.wip import assignee_starting_work, ensure_can_start_task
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

    The actor must be allowed to write tasks in the task's team. A missing or deleted task, one in a
    deleted project and one in a team the actor is not in all give the same `NotFound`, so ids
    don't leak existence. An edit based on an older `version` than the task's is refused with
    `TaskVersionConflict` carrying the task as it now is, so the caller can show what changed.
    A new assignee must be a contributor or owner of the team, checked holding their membership
    lock, so a concurrent removal or demotion (which unassigns their open tasks) can't miss
    this task. An edit that puts the task in
    progress for someone (a new status, a new assignee, or both) is refused with
    `WipLimitExceeded` when they are already at their WIP limit in the team. A new status puts the
    task at the bottom of that board column (or, for done and cancelled, which order by finish
    time, gives it no position) and stamps when the task was finished (or clears it).
    A new status or assignee takes the project's lock first, as moves do, then the membership
    lock of the new assignee or of anyone the edit starts work for (project → membership →
    tasks). When
    something really changes, the task's version goes up, the before/after values are audited and
    a "task updated" event is queued for the team's webhooks; an edit that changes nothing does
    none of that.
    """
    task = await uow.tasks.get(cmd.task_id)
    project = await uow.find_project(task.project_id) if task is not None else None
    if task is None or project is None:
        raise NotFound("team")
    await uow.authorize(actor, Action.TASK_WRITE, team_id=project.team_id)
    ensure_unchanged_since_read(task, cmd.version)
    # Read before editing: a query flushes pending changes, and the save must be what writes.
    if changes_status_or_assignee(cmd.edits, task):
        await uow.lock_project(task.project_id)
    if is_new_assignee(cmd.edits.assignee_id, task):
        await validate_assignee(uow, cmd.edits.assignee_id, project.team_id)
    await check_wip_limit(uow, project.team_id, task, cmd.edits)
    status = new_status(cmd.edits.status, task)
    position = await place_in_column(uow, task, status) if status is not None else None
    changed = task.edit(cmd.edits)
    if not changed:
        return task
    if status is not None:
        task.position = position
        task.stamp_finished(cmd.now)
    await uow.tasks.save(task)
    await record_task_updated(uow, actor, project.team_id, task, changed)
    await uow.enqueue_event(project.team_id, TASK_UPDATED, task_updated_payload(task, changed))
    return task


def new_status(status: TaskStatus | Unset, task: Task) -> TaskStatus | None:
    """The status the edit gives the task, or None when it keeps the one it has."""
    if status is UNSET or status == task.status:
        return None
    return status


async def place_in_column(uow: UpdateTaskUnitOfWork, task: Task, status: TaskStatus) -> int | None:
    """The task's position in the board column it moves to: the bottom of an open column, or
    None in done and cancelled, which order by finish time.

    Call holding the project's lock, which keeps anyone else from adding to the column until the
    edit commits. The gap the task leaves in its old column is harmless: the board orders by
    position, and the next move there renumbers the column.
    """
    if not is_ordered_by_hand(status):
        return None
    return await uow.tasks.next_position(task.project_id, status)


def changes_status_or_assignee(edits: TaskEdits, task: Task) -> bool:
    """True when the edit gives the task a new status or a new assignee.

    Such an edit takes the project's lock, as moves do: a move that checked the assignee's WIP
    limit then relies on neither changing before it saves.
    """
    return new_status(edits.status, task) is not None or is_new_assignee(edits.assignee_id, task)


async def check_wip_limit(
    uow: UpdateTaskUnitOfWork, team_id: uuid.UUID, task: Task, edits: TaskEdits
) -> None:
    """Refuse an edit that puts the task in progress for someone already at their WIP limit.

    Takes that person's membership lock (after the project's, before the task's), so concurrent
    writes that start work for one person queue up and each counts the ones before it. Someone
    with no limit, or no longer in the team, is not limited.
    """
    status = task.status if edits.status is UNSET else edits.status
    assignee_id = task.assignee_id if edits.assignee_id is UNSET else edits.assignee_id
    user_id = assignee_starting_work(task, TaskStatus(status), assignee_id)
    if user_id is None:
        return
    membership = await uow.lock_membership(user_id, team_id)
    if membership is None or membership.wip_limit is None:
        return
    project_ids = await uow.list_project_ids(team_id)
    ensure_can_start_task(
        membership.wip_limit, await uow.tasks.count_in_progress(user_id, project_ids)
    )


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

    Keeping the current assignee is never checked: a member who becomes a viewer or leaves the
    team is taken off their open tasks then.
    """
    return assignee_id is not UNSET and assignee_id != task.assignee_id


async def validate_assignee(
    uow: UpdateTaskUnitOfWork, user_id: uuid.UUID | None, team_id: uuid.UUID
) -> None:
    """Refuse an assignee who is not a contributor or owner of the team, so nothing changes."""
    if await is_unassignable(uow, user_id, team_id):
        raise DomainValidationError(
            "invalid_assignee", "The assignee must be a contributor or owner of this team."
        )


async def is_unassignable(
    uow: UpdateTaskUnitOfWork, user_id: uuid.UUID | None, team_id: uuid.UUID
) -> bool:
    """True when a user is named who is not in the team or whose role can't work on tasks.

    Naming no user is fine: the task is simply unassigned. A named user's membership stays
    locked until the edit commits, so their removal or demotion waits for it.
    """
    if user_id is None:
        return False
    membership = await uow.lock_membership(user_id, team_id)
    return membership is None or not membership.role.can(Action.TASK_WRITE)


async def record_task_updated(
    uow: UpdateTaskUnitOfWork,
    actor: Actor,
    team_id: uuid.UUID,
    task: Task,
    changed: dict[str, tuple[object, object]],
) -> None:
    """Audit that the actor changed these fields of the task, with their old and new values."""
    await uow.record_entry(
        team_id=team_id,
        actor_id=actor.user_id,
        action="task.updated",
        entity_type="task",
        entity_id=task.id,
        changes={"key": task.key, **task_changes(changed)},
    )
