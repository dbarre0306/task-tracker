import uuid

from app.modules.tasks.domain.task import Task
from app.modules.tasks.features.find_task import handler
from app.modules.tasks.features.find_task.handler import FindTask
from app.modules.tasks.features.find_task.unit_of_work import FindTaskUnitOfWork
from tests.helpers.uow import fake_uow


class FakeTasks:
    def __init__(self, *tasks: Task) -> None:
        self._by_id = {t.id: t for t in tasks}

    async def get(self, task_id: uuid.UUID) -> Task | None:
        return self._by_id.get(task_id)


async def test_finds_the_task_by_id() -> None:
    task = Task(uuid.uuid4(), "API", 7, "Fix login", uuid.uuid4())
    uow = fake_uow(FindTaskUnitOfWork, tasks=FakeTasks(task))

    assert await handler.handle(FindTask(task.id), uow) is task


async def test_unknown_id_finds_nothing() -> None:
    uow = fake_uow(FindTaskUnitOfWork, tasks=FakeTasks())

    assert await handler.handle(FindTask(uuid.uuid4()), uow) is None
