import uuid
from dataclasses import dataclass

from app.queries.tasks.get_board.model import BOARD_LIMIT, BoardCard
from app.queries.tasks.get_board.unit_of_work import GetBoardUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class GetBoard:
    project_id: uuid.UUID


@dataclass(frozen=True)
class Board:
    cards: list[BoardCard]
    has_more: bool
    """True when the project has more live tasks than a board shows (`BOARD_LIMIT`)."""


async def handle(cmd: GetBoard, actor: Actor, uow: GetBoardUnitOfWork) -> Board:
    """The project's live tasks in board order, with assignee names.

    Anyone in the project's org may see the board. A missing or deleted project gets the same
    `NotFound` as one in an org the actor is not in, so ids don't leak existence.
    """
    project = await uow.find_project(cmd.project_id)
    if project is None:
        raise NotFound("organization")
    await uow.authorize(actor, Action.ORG_READ, org_id=project.org_id)
    cards, has_more = await uow.board.cards(project.id, BOARD_LIMIT)
    return Board(cards, has_more)
