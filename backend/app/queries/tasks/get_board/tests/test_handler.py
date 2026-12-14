import uuid
from collections.abc import Mapping
from datetime import UTC, datetime

import pytest

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.domain.task import Priority, TaskStatus
from app.queries.tasks.get_board import handler
from app.queries.tasks.get_board.handler import GetBoard
from app.queries.tasks.get_board.model import BoardCard, ColumnCount
from app.queries.tasks.get_board.unit_of_work import GetBoardUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Role
from tests.helpers.authz import authorize_as
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
PROJECT = ProjectDTO(id=uuid.uuid4(), team_id=uuid.uuid4(), key="API", name="Public API")
NOW = datetime(2027, 3, 15, 12, tzinfo=UTC)
LIMITS = {s: 50 for s in TaskStatus} | {TaskStatus.DONE: 100}


class FakeBoard:
    def __init__(self, *cards: BoardCard) -> None:
        self._cards = list(cards)
        self.asked: list[tuple[object, ...]] = []

    async def cards(
        self, project_id: uuid.UUID, limits: Mapping[TaskStatus, int], finished_since: datetime
    ) -> list[BoardCard]:
        self.asked.append(("cards", project_id, dict(limits), finished_since))
        return self._cards

    async def counts(
        self, project_id: uuid.UUID, finished_since: datetime
    ) -> dict[TaskStatus, ColumnCount]:
        self.asked.append(("counts", project_id, finished_since))
        # Out of board order, to check the handler puts the columns in order.
        return {s: ColumnCount(s, 1, 2) for s in reversed(TaskStatus)}


def _card(number: int) -> BoardCard:
    return BoardCard(
        uuid.uuid4(),
        number,
        f"API-{number}",
        "T",
        TaskStatus.TODO,
        Priority.LOW,
        0,
        None,
        None,
        None,
    )


def _uow(
    board: FakeBoard, project: ProjectDTO | None = PROJECT, role: Role | None = Role.VIEWER
) -> GetBoardUnitOfWork:
    async def find_project(project_id: uuid.UUID) -> ProjectDTO | None:
        return project

    return fake_uow(
        GetBoardUnitOfWork, board=board, authorize=authorize_as(role), find_project=find_project
    )


@pytest.mark.parametrize("role", [Role.VIEWER, Role.CONTRIBUTOR, Role.OWNER])
async def test_every_member_sees_the_board_with_its_columns_in_order(role: Role) -> None:
    card = _card(1)
    board = FakeBoard(card)

    result = await handler.handle(GetBoard(PROJECT.id, LIMITS, NOW), ACTOR, _uow(board, role=role))

    assert result.cards == [card]
    assert [c.status for c in result.columns] == list(TaskStatus)
    assert result.finished_shown_days == 14


async def test_asks_for_each_columns_limit_and_finished_tasks_of_the_last_two_weeks() -> None:
    board = FakeBoard()

    await handler.handle(GetBoard(PROJECT.id, LIMITS, NOW), ACTOR, _uow(board))

    since = datetime(2027, 3, 1, 12, tzinfo=UTC)
    assert board.asked == [
        ("cards", PROJECT.id, LIMITS, since),
        ("counts", PROJECT.id, since),
    ]


async def test_unknown_project_and_outsider_get_the_same_not_found() -> None:
    board = FakeBoard(_card(1))

    with pytest.raises(NotFound) as unknown:
        await handler.handle(GetBoard(PROJECT.id, LIMITS, NOW), ACTOR, _uow(board, project=None))
    with pytest.raises(NotFound) as outsider:
        await handler.handle(GetBoard(PROJECT.id, LIMITS, NOW), ACTOR, _uow(board, role=None))

    assert unknown.value.message == outsider.value.message
    assert board.asked == []
