import uuid

import pytest

from app.modules.projects.domain.project import Project
from app.modules.projects.features.allocate_task_number import handler
from app.modules.projects.features.allocate_task_number.handler import AllocateTaskNumber
from app.modules.projects.features.allocate_task_number.unit_of_work import (
    AllocateTaskNumberUnitOfWork,
)
from app.shared.domain.errors import NotFound
from tests.helpers.uow import fake_uow


class FakeProjects:
    def __init__(self, *projects: Project) -> None:
        self._by_id = {p.id: p for p in projects}

    async def lock(self, project_id: uuid.UUID) -> Project | None:
        return self._by_id.get(project_id)


def _uow(*projects: Project) -> AllocateTaskNumberUnitOfWork:
    return fake_uow(AllocateTaskNumberUnitOfWork, projects=FakeProjects(*projects))


async def test_numbers_are_sequential_from_one() -> None:
    project = Project(uuid.uuid4(), "API", "Public API")
    uow = _uow(project)

    numbers = [await handler.handle(AllocateTaskNumber(project.id), uow) for _ in range(3)]

    assert numbers == [1, 2, 3]


async def test_unknown_project_is_not_found() -> None:
    with pytest.raises(NotFound):
        await handler.handle(AllocateTaskNumber(uuid.uuid4()), _uow())
