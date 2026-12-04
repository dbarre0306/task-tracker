import uuid
from dataclasses import dataclass
from datetime import datetime

from app.modules.tasks.domain.board import finished_since, move_on_board, repositioned
from app.modules.tasks.domain.task import Task, TaskStatus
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
    """Where in that column, 0 at the top; past the bottom means the bottom."""
    now: datetime


async def handle(cmd: MoveTask, actor: Actor, uow: MoveTaskUnitOfWork) -> Task:
    """Move the task to `position` in the `status` column of its project's board.

    The actor must be allowed to write tasks in the task's org. A missing or deleted task, one in
    a deleted project and one in an org the actor is not in all give the same `NotFound`, so ids
    don't leak existence.

    Locks in the order project → tasks: the project first, so moves in a project queue up (a
    column's row locks alone can't hold back a task about to join it), then the task, reloaded so
    its column is current, then the source and target columns. Both columns come out numbered
    0, 1, 2, ... with no gaps or ties, so concurrent moves never leave two tasks in one place.
    A column holds only the tasks on the board (open, or finished in the last two weeks), so a
    move locks and renumbers those alone. A new status stamps when the task was finished (or
    clears it, when it is open again). Only the moved task counts as edited: its version goes up,
    the change is audited and a "task updated" event is queued. Its neighbours just shift,
    keeping their versions so their open edits don't turn into conflicts. A move to where the
    task already is changes nothing.
    """
    found = await uow.tasks.get(cmd.task_id)
    project = await uow.find_project(found.project_id) if found is not None else None
    if found is None or project is None:
        raise NotFound("organization")
    await uow.authorize(actor, Action.TASK_WRITE, org_id=project.org_id)
    await uow.lock_project(project.id)
    task = await uow.tasks.lock(cmd.task_id)
    if task is None:  # deleted while we waited for the project's lock
        raise NotFound("organization")
    source = TaskStatus(task.status)
    columns = await uow.tasks.lock_columns(
        project.id, {source, cmd.status}, finished_since(cmd.now)
    )
    positions = move_on_board(columns, task.id, source, cmd.status, cmd.position)
    await uow.tasks.set_positions(neighbours_only(repositioned(columns, positions), task))
    changed = task.move(cmd.status, positions[task.id])
    if not changed:
        return task
    if "status" in changed:
        task.stamp_finished(cmd.now)
    await uow.tasks.save(task)
    await record_task_moved(uow, actor, project.org_id, task, changed)
    await uow.enqueue_event(project.org_id, TASK_UPDATED, task_moved_payload(task, changed))
    return task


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
