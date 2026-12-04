import uuid

import pytest

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.domain.task import Priority, TaskStatus
from app.queries.tasks.get_board import handler
from app.queries.tasks.get_board.handler import GetBoard
from app.queries.tasks.get_board.model import BOARD_LIMIT, BoardCard
from app.queries.tasks.get_board.unit_of_work import GetBoardUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Role
from tests.helpers.authz import authorize_as
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
PROJECT = ProjectDTO(id=uuid.uuid4(), org_id=uuid.uuid4(), key="API", name="Public API")


class FakeBoard:
    def __init__(self, *cards: BoardCard) -> None:
        self._cards = list(cards)
        self.asked: tuple[uuid.UUID, int] | None = None

    async def cards(self, project_id: uuid.UUID, limit: int) -> tuple[list[BoardCard], bool]:
        self.asked = (project_id, limit)
        return self._cards, True


def _card(number: int) -> BoardCard:
    return BoardCard(
        uuid.uuid4(), number, f"API-{number}", "T", TaskStatus.TODO, Priority.LOW, 0, None, None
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
async def test_every_member_sees_the_board(role: Role) -> None:
    card = _card(1)
    board = FakeBoard(card)

    result = await handler.handle(GetBoard(PROJECT.id), ACTOR, _uow(board, role=role))

    assert (result.cards, result.has_more) == ([card], True)
    assert board.asked == (PROJECT.id, BOARD_LIMIT)


async def test_unknown_project_and_outsider_get_the_same_not_found() -> None:
    board = FakeBoard(_card(1))

    with pytest.raises(NotFound) as unknown:
        await handler.handle(GetBoard(PROJECT.id), ACTOR, _uow(board, project=None))
    with pytest.raises(NotFound) as outsider:
        await handler.handle(GetBoard(PROJECT.id), ACTOR, _uow(board, role=None))

    assert unknown.value.message == outsider.value.message
    assert board.asked is None
