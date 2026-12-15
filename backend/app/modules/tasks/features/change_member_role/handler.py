import uuid
from dataclasses import dataclass

from app.modules.tasks.domain.task import Task, TaskEdits
from app.modules.tasks.features.change_member_role.events import (
    TASK_UPDATED,
    task_unassigned_changes,
    task_unassigned_payload,
)
from app.modules.tasks.features.change_member_role.unit_of_work import ChangeMemberRoleUnitOfWork
from app.modules.teams.features.change_member_role.local_endpoint import RoleChangeDTO
from app.shared.actor import Actor
from app.shared.domain.permissions import Action, Role


@dataclass(frozen=True)
class ChangeMemberRole:
    team_id: uuid.UUID
    user_id: uuid.UUID
    role: Role


@dataclass(frozen=True)
class MemberRoleChanged:
    member: RoleChangeDTO
    unassigned_tasks: int
    """How many of their open tasks were left with no assignee (only a viewer loses them)."""


def cannot_work_on_tasks(role: Role) -> bool:
    """Whether someone with the role may not be assigned tasks (a viewer)."""
    return not role.can(Action.TASK_WRITE)


async def handle(
    cmd: ChangeMemberRole, actor: Actor, uow: ChangeMemberRoleUnitOfWork
) -> MemberRoleChanged:
    """Give the team's member a new role; one that can't work on tasks (viewer) also takes them
    off their open tasks in the team.

    Only owners may (`TEAM_MANAGE`). The membership rules (not a member is `NotFound`, the only
    owner can't be demoted) are the teams module's, which locks the membership first, so nobody
    can assign the member a task while this runs (membership → tasks). Each to-do and in-progress
    task that loses its assignee is audited and sent as a "task updated" event as any edit would
    be; done and cancelled tasks keep their assignee, as history.
    """
    await uow.authorize(actor, Action.TEAM_MANAGE, team_id=cmd.team_id)
    member = await uow.change_member_role(cmd.team_id, cmd.user_id, cmd.role, actor.user_id)
    unassigned = 0
    if cannot_work_on_tasks(member.role):
        unassigned = await unassign_open_tasks(uow, actor, cmd.team_id, cmd.user_id)
    return MemberRoleChanged(member, unassigned)


async def unassign_open_tasks(
    uow: ChangeMemberRoleUnitOfWork, actor: Actor, team_id: uuid.UUID, user_id: uuid.UUID
) -> int:
    """Take the user off their open tasks in the team, audited and sent to the team's webhooks;
    return how many there were."""
    project_ids = await uow.list_project_ids(team_id)
    tasks = await uow.tasks.lock_open_assigned_to(user_id, project_ids)
    for task in tasks:
        task.edit(TaskEdits(assignee_id=None))
        await uow.tasks.save(task)
        await record_task_unassigned(uow, actor, team_id, task, user_id)
        await uow.enqueue_event(team_id, TASK_UPDATED, task_unassigned_payload(task, user_id))
    return len(tasks)


async def record_task_unassigned(
    uow: ChangeMemberRoleUnitOfWork,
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
