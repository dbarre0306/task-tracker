import uuid
from dataclasses import dataclass
from datetime import datetime

from app.modules.tasks.domain.board import columns_to_renumber, move_on_board, repositioned
from app.modules.tasks.domain.task import Task, TaskStatus
from app.modules.tasks.domain.wip import assignee_starting_work, ensure_can_start_task
from app.modules.tasks.features.move_task.events import (
    TASK_UPDATED,
    task_changes,
    task_moved_payload,
)
from app.modules.tasks.features.move_task.unit_of_work import MoveTaskUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class MoveTask:
    task_id: uuid.UUID
    status: TaskStatus
    """The board column to put the task in."""
    position: int
    """Where in that column, 0 at the top; past the bottom means the bottom. Ignored for done
    and cancelled, which show the latest finished first."""
    now: datetime


async def handle(cmd: MoveTask, actor: Actor, uow: MoveTaskUnitOfWork) -> Task:
    """Move the task to `position` in the `status` column of its project's board.

    The actor must be allowed to write tasks in the task's org. A missing or deleted task, one in
    a deleted project and one in an org the actor is not in all give the same `NotFound`, so ids
    don't leak existence.

    Locks in the order project → membership → tasks: the project first, so moves in a project
    queue up (a column's row locks alone can't hold back a task about to join it); then, when the
    move puts the task in progress for its assignee, their membership, to check their WIP limit
    (`WipLimitExceeded` if they are at it); then the task, reloaded so its column is current, then
    the source and target columns that are ordered by hand (to do, in progress). Those come out
    numbered 0, 1, 2, ... with no gaps or ties, so concurrent moves never leave two tasks in one
    place. Done and cancelled order by finish time instead: a task moved there gets no position
    and goes to the top, and a move within one of them changes nothing. A new status stamps when
    the task was finished (or clears it, when it is open again). Only the moved task counts as
    edited: its version goes up, the change is audited and a "task updated" event is queued. Its
    neighbours just shift, keeping their versions so their open edits don't turn into conflicts.
    A move to where the task already is changes nothing.
    """
    found = await uow.tasks.get(cmd.task_id)
    project = await uow.find_project(found.project_id) if found is not None else None
    if found is None or project is None:
        raise NotFound("organization")
    await uow.authorize(actor, Action.TASK_WRITE, org_id=project.org_id)
    await uow.lock_project(project.id)
    # Status and assignee only change under the project's lock, so this read stays true.
    current = await uow.tasks.reload(cmd.task_id)
    if current is None:  # deleted while we waited for the project's lock
        raise NotFound("organization")
    await check_wip_limit(uow, project.org_id, current, cmd.status)
    task = await uow.tasks.lock(cmd.task_id)
    if task is None:  # deleted while we waited for the project's lock
        raise NotFound("organization")
    source = TaskStatus(task.status)
    columns = await uow.tasks.lock_columns(project.id, columns_to_renumber(source, cmd.status))
    positions = move_on_board(columns, task.id, source, cmd.status, cmd.position)
    await uow.tasks.set_positions(neighbours_only(repositioned(columns, positions), task))
    changed = task.move(cmd.status, positions.get(task.id))
    if not changed:
        return task
    if "status" in changed:
        task.stamp_finished(cmd.now)
    await uow.tasks.save(task)
    await record_task_moved(uow, actor, project.org_id, task, changed)
    await uow.enqueue_event(project.org_id, TASK_UPDATED, task_moved_payload(task, changed))
    return task


async def check_wip_limit(
    uow: MoveTaskUnitOfWork, org_id: uuid.UUID, task: Task, status: TaskStatus
) -> None:
    """Refuse a move that puts the task in progress for an assignee already at their WIP limit.

    Takes the assignee's membership lock (after the project's, before the task's), so concurrent
    writes that start work for one person queue up and each counts the ones before it. Someone
    with no limit, or no longer in the org, is not limited.
    """
    user_id = assignee_starting_work(task, status, task.assignee_id)
    if user_id is None:
        return
    membership = await uow.lock_membership(user_id, org_id)
    if membership is None or membership.wip_limit is None:
        return
    project_ids = await uow.list_project_ids(org_id)
    ensure_can_start_task(
        membership.wip_limit, await uow.tasks.count_in_progress(user_id, project_ids)
    )


def neighbours_only(positions: dict[uuid.UUID, int], task: Task) -> dict[uuid.UUID, int]:
    """The new positions of the other tasks; the moved one is saved as an edit of its own."""
    return {task_id: p for task_id, p in positions.items() if task_id != task.id}


async def record_task_moved(
    uow: MoveTaskUnitOfWork,
    actor: Actor,
    org_id: uuid.UUID,
    task: Task,
    changed: dict[str, tuple[object, object]],
) -> None:
    """Audit that the actor moved the task, with its old and new status and position."""
    await uow.record_entry(
        org_id=org_id,
        actor_id=actor.user_id,
        action="task.moved",
        entity_type="task",
        entity_id=task.id,
        changes={"key": task.key, **task_changes(changed)},
    )
