import uuid
from dataclasses import dataclass
from datetime import date

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.domain.task import Priority, Task, TaskStatus
from app.modules.tasks.features.create_task.events import TASK_CREATED, task_created_payload
from app.modules.tasks.features.create_task.unit_of_work import CreateTaskUnitOfWork
from app.shared.actor import Actor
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
    The creation is audited and a "task created" event is queued for the org's webhooks, all in the
    same transaction.
    The task starts as a to-do at the bottom of the board's to-do column; priority defaults to
    medium. An assignee must belong to the
    project's org with a role that can write tasks (not a viewer), otherwise nothing is created.
    """
    project = await find_project(uow, cmd.project_id)
    await uow.authorize(actor, Action.TASK_WRITE, org_id=project.org_id)
    await validate_assignee(uow, cmd.assignee_id, project.org_id)
    # Allocating the number locks the project, so no one else adds to the column meanwhile.
    number = await uow.allocate_task_number(project.id)
    position = await uow.tasks.next_position(project.id, TaskStatus.TODO)
    task = Task(
        project_id=project.id,
        project_key=project.key,
        number=number,
        title=cmd.title,
        reporter_id=actor.user_id,
        priority=cmd.priority,
        description=cmd.description,
        assignee_id=cmd.assignee_id,
        due_date=cmd.due_date,
        position=position,
    )
    await uow.tasks.add(task)
    await record_task_created(uow, actor, project.org_id, task)
    await uow.enqueue_event(project.org_id, TASK_CREATED, task_created_payload(task))
    return task


async def record_task_created(
    uow: CreateTaskUnitOfWork, actor: Actor, org_id: uuid.UUID, task: Task
) -> None:
    """Audit that the actor created the task."""
    await uow.record_entry(
        org_id=org_id,
        actor_id=actor.user_id,
        action="task.created",
        entity_type="task",
        entity_id=task.id,
        changes={"after": task_created_payload(task)},
    )


async def find_project(uow: CreateTaskUnitOfWork, project_id: uuid.UUID) -> ProjectDTO:
    """The project, or the same `NotFound` as for an org the actor is not in (no id leaks)."""
    project = await uow.find_project(project_id)
    if project is None:
        raise NotFound("organization")
    return project


async def validate_assignee(
    uow: CreateTaskUnitOfWork, user_id: uuid.UUID | None, org_id: uuid.UUID
) -> None:
    """Refuse an assignee who is not a contributor or owner of the org, so nothing is created."""
    if await is_unassignable(uow, user_id, org_id):
        raise DomainValidationError(
            "invalid_assignee", "The assignee must be a contributor or owner of this organization."
        )


async def is_unassignable(
    uow: CreateTaskUnitOfWork, user_id: uuid.UUID | None, org_id: uuid.UUID
) -> bool:
    """True when a user is named who is not in the org or whose role can't work on tasks.

    Naming no user is fine: the task is simply unassigned.
    """
    if user_id is None:
        return False
    role = await uow.org_roles.get(user_id, org_id)
    return role is None or not role.can(Action.TASK_WRITE)
