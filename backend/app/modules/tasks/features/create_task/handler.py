import uuid
from dataclasses import dataclass
from datetime import date

from app.modules.tasks.domain.task import Priority, Task
from app.modules.tasks.features.create_task.unit_of_work import CreateTaskUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.authorization import authorize
from app.shared.domain.errors import DomainValidationError, NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class CreateTask:
    project_id: uuid.UUID
    title: str
    description: str = ""
    priority: Priority = Priority.MEDIUM
    assignee_id: uuid.UUID | None = None
    due_date: date | None = None


async def handle(cmd: CreateTask, actor: Actor, uow: CreateTaskUnitOfWork) -> Task:
    """Create a task in the project, reported by the actor.

    The actor must be allowed to write tasks in the project's org. A missing project gets the same
    `NotFound` as one in an org the actor is not in, so ids don't leak existence.
    The task starts as a to-do; priority defaults to medium. An assignee must belong to the
    project's org with a role that can write tasks (not a viewer), otherwise nothing is created.
    """
    project = await uow.find_project(cmd.project_id)
    if project is None:
        raise NotFound("organization")
    await authorize(uow, actor, Action.TASK_WRITE, org_id=project.org_id)
    if await is_unassignable(uow, cmd.assignee_id, project.org_id):
        raise DomainValidationError(
            "invalid_assignee", "The assignee must be a contributor or owner of this organization."
        )
    number = await uow.tasks.next_number(project.id)
    task = Task(
        project_id=project.id,
        number=number,
        title=cmd.title,
        reporter_id=actor.user_id,
        priority=cmd.priority,
    )
    task.description = cmd.description
    task.assignee_id = cmd.assignee_id
    task.due_date = cmd.due_date
    await uow.tasks.add(task)
    return task


async def is_unassignable(
    uow: CreateTaskUnitOfWork, user_id: uuid.UUID | None, org_id: uuid.UUID
) -> bool:
    """True when a user is named who is not in the org or whose role can't work on tasks.

    Naming no user is fine: the task is simply unassigned.
    """
    if user_id is None:
        return False
    membership = await uow.memberships.get(user_id, org_id)
    return membership is None or not membership.role.can(Action.TASK_WRITE)
