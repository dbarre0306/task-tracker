import uuid
from dataclasses import dataclass

from app.modules.tasks.domain.task import Task, TaskEdits
from app.modules.tasks.features.remove_member.events import (
    TASK_UPDATED,
    task_unassigned_changes,
    task_unassigned_payload,
)
from app.modules.tasks.features.remove_member.unit_of_work import RemoveMemberUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class RemoveMember:
    team_id: uuid.UUID
    user_id: uuid.UUID


async def handle(cmd: RemoveMember, actor: Actor, uow: RemoveMemberUnitOfWork) -> int:
    """Take the user out of the team and off their open tasks there; return how many tasks lost
    their assignee.

    Only owners may (`TEAM_MANAGE`). The membership rules (not a member is `NotFound`, the only
    owner can't leave) are the teams module's, which locks the membership first, so nobody can
    assign the user a task while this runs (membership → tasks). Every to-do and in-progress task
    of theirs in the team's live projects becomes unassigned, each audited and sent as a "task
    updated" event as any edit would be; done and cancelled tasks keep their assignee, as history.
    """
    await uow.authorize(actor, Action.TEAM_MANAGE, team_id=cmd.team_id)
    await uow.remove_member(cmd.team_id, cmd.user_id, actor.user_id)
    return await unassign_open_tasks(uow, actor, cmd.team_id, cmd.user_id)


async def unassign_open_tasks(
    uow: RemoveMemberUnitOfWork, actor: Actor, team_id: uuid.UUID, user_id: uuid.UUID
) -> int:
    """Take the user off their open tasks in the team, audited and sent to the team's webhooks;
    return how many there were."""
    project_ids = await uow.list_project_ids(team_id)
    tasks = await uow.tasks.lock_open_assigned_to(user_id, project_ids)
    for task in tasks:
        task.edit(TaskEdits(assignee_id=None))
        await uow.tasks.save(task)
        await record_task_unassigned(uow, actor, team_id, task, user_id)
        await uow.enqueue_event(
            team_id, TASK_UPDATED, task_unassigned_payload(task, user_id)
        )
    return len(tasks)


async def record_task_unassigned(
    uow: RemoveMemberUnitOfWork,
    actor: Actor,
    team_id: uuid.UUID,
    task: Task,
    previous_assignee_id: uuid.UUID,
) -> None:
    """Audit that the actor's change left the task with no assignee."""
    await uow.record_entry(
        team_id=team_id,
        actor_id=actor.user_id,
        action="task.updated",
        entity_type="task",
        entity_id=task.id,
        changes={"key": task.key, **task_unassigned_changes(previous_assignee_id)},
    )
