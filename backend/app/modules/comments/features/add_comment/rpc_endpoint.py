from datetime import datetime

from fastapi import APIRouter, Depends

from app.modules.comments.features.add_comment import handler
from app.modules.comments.features.add_comment.schemas import (
    CommentOut,
    CommentsAddRequest,
    CommentsAddResponse,
)
from app.modules.comments.features.add_comment.unit_of_work import AddCommentUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.clock import now
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "comments.add", response_model=CommentsAddResponse)
async def comments_add(
    body: CommentsAddRequest,
    uow: AddCommentUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
    created_at: datetime = Depends(now),
) -> CommentsAddResponse:
    cmd = handler.AddComment(body.task_id, body.body, created_at)
    comment = await handler.handle(cmd, actor, uow)
    return CommentsAddResponse(
        comment=CommentOut(
            id=comment.id,
            task_id=comment.task_id,
            author_id=comment.author_id,
            body=comment.body,
            created_at=created_at,
        )
    )
