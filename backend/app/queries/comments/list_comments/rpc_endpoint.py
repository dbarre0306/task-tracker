from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.comments.list_comments import handler
from app.queries.comments.list_comments.schemas import (
    CommentListItemOut,
    CommentsListRequest,
    CommentsListResponse,
)
from app.queries.comments.list_comments.unit_of_work import ListCommentsUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "comments.list", response_model=CommentsListResponse)
async def comments_list(
    params: Annotated[CommentsListRequest, Query()],
    uow: ListCommentsUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> CommentsListResponse:
    cmd = handler.ListComments(params.task_id, params.limit)
    page = await handler.handle(cmd, actor, uow)
    return CommentsListResponse(
        comments=[
            CommentListItemOut.model_validate(c, from_attributes=True) for c in page.comments
        ],
        has_more=page.has_more,
    )
