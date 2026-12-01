import uuid
from dataclasses import dataclass

from app.modules.tasks.domain.task import Task
from app.modules.tasks.features.create_task.unit_of_work import CreateTaskUnitOfWork
from app.shared.actor import Actor


@dataclass(frozen=True)
class CreateTask:
    project_id: uuid.UUID
    title: str


async def handle(cmd: CreateTask, actor: Actor, uow: CreateTaskUnitOfWork) -> Task:
    """Create a task in the project, reported by the actor.

    The caller has already checked the project exists and the actor may write in its org.
    The task starts as a medium-priority to-do.
    """
    number = await uow.tasks.next_number(cmd.project_id)
    task = Task(
        project_id=cmd.project_id, number=number, title=cmd.title, reporter_id=actor.user_id
    )
    await uow.tasks.add(task)
    return task
