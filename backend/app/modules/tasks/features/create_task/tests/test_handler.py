import uuid

from app.modules.tasks.domain.task import Priority, Task, TaskStatus
from app.modules.tasks.features.create_task import handler
from app.modules.tasks.features.create_task.handler import CreateTask
from app.modules.tasks.features.create_task.unit_of_work import CreateTaskUnitOfWork
from app.shared.actor import Actor
from tests.helpers.uow import fake_uow


class FakeTasks:
    def __init__(self, next_number: int = 1) -> None:
        self._next_number = next_number
        self.added: list[Task] = []

    async def next_number(self, project_id: uuid.UUID) -> int:
        return self._next_number

    async def add(self, task: Task) -> None:
        self.added.append(task)


async def test_creates_a_default_task_in_the_project() -> None:
    project_id, actor, tasks = uuid.uuid4(), Actor(uuid.uuid4()), FakeTasks(next_number=7)
    uow = fake_uow(CreateTaskUnitOfWork, tasks=tasks)

    task = await handler.handle(CreateTask(project_id, "Fix login"), actor, uow)

    assert tasks.added == [task]
    assert (task.project_id, task.number, task.title) == (project_id, 7, "Fix login")
    assert task.reporter_id == actor.user_id
    assert (task.status, task.priority) == (TaskStatus.TODO, Priority.MEDIUM)
