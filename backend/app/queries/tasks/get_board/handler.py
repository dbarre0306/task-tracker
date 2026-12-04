import uuid
from dataclasses import dataclass
from datetime import datetime

from app.modules.tasks.domain.board import FINISHED_SHOWN_FOR, finished_since
from app.modules.tasks.domain.task import TaskStatus
from app.queries.tasks.get_board.model import BoardCard, ColumnCount
from app.queries.tasks.get_board.unit_of_work import GetBoardUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class GetBoard:
    project_id: uuid.UUID
    limits: dict[TaskStatus, int]
    """How many cards to send from the top of each column."""
    now: datetime


@dataclass(frozen=True)
class Board:
    cards: list[BoardCard]
    columns: list[ColumnCount]
    """Every status in board order, with its counts."""
    finished_shown_days: int
    """How long a finished task stays on the board."""


async def handle(cmd: GetBoard, actor: Actor, uow: GetBoardUnitOfWork) -> Board:
    """The top cards of each column of the project's board, with assignee names and counts.

    A column is the project's live tasks with that status, except that a done or cancelled task
    leaves the board two weeks after it was finished (it is still in the list): so the board
    stays readable, and a move locks and renumbers a bounded column, however many tasks a
    project finishes. Each column sends its top `limits[status]` cards; its count says how many
    more there are, and how many finished ones have left the board.

    Anyone in the project's org may see the board. A missing or deleted project gets the same
    `NotFound` as one in an org the actor is not in, so ids don't leak existence.
    """
    project = await uow.find_project(cmd.project_id)
    if project is None:
        raise NotFound("organization")
    await uow.authorize(actor, Action.ORG_READ, org_id=project.org_id)
    since = finished_since(cmd.now)
    cards = await uow.board.cards(project.id, cmd.limits, since)
    counts = await uow.board.counts(project.id, since)
    return Board(cards, [counts[s] for s in TaskStatus], FINISHED_SHOWN_FOR.days)
