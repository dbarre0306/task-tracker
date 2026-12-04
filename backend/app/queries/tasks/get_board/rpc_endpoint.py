from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.tasks.get_board import handler
from app.queries.tasks.get_board.schemas import (
    BoardCardOut,
    BoardColumnOut,
    TasksBoardRequest,
    TasksBoardResponse,
)
from app.queries.tasks.get_board.unit_of_work import GetBoardUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.clock import now
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "tasks.board", response_model=TasksBoardResponse)
async def tasks_board(
    params: Annotated[TasksBoardRequest, Query()],
    uow: GetBoardUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
    at: datetime = Depends(now),
) -> TasksBoardResponse:
    cmd = handler.GetBoard(params.project_id, params.limits(), at)
    board = await handler.handle(cmd, actor, uow)
    return TasksBoardResponse(
        tasks=[BoardCardOut.model_validate(c, from_attributes=True) for c in board.cards],
        columns=[BoardColumnOut.model_validate(c, from_attributes=True) for c in board.columns],
        finished_shown_days=board.finished_shown_days,
    )
