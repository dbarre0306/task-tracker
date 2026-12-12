from datetime import datetime

from fastapi import APIRouter, Depends

from app.modules.comments.features.delete_comment import handler
from app.modules.comments.features.delete_comment.schemas import (
    CommentsDeleteRequest,
    CommentsDeleteResponse,
)
from app.modules.comments.features.delete_comment.unit_of_work import (
    DeleteCommentUnitOfWork,
    get_uow,
)
from app.shared.actor import Actor
from app.shared.clock import now
from app.shared.http.auth import current_actor
from app.shared.http.rpc import rpc_post

router = APIRouter()


@rpc_post(router, "comments.delete", response_model=CommentsDeleteResponse)
async def comments_delete(
    body: CommentsDeleteRequest,
    uow: DeleteCommentUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
    deleted_at: datetime = Depends(now),
) -> CommentsDeleteResponse:
    await handler.handle(handler.DeleteComment(body.comment_id, deleted_at), actor, uow)
    return CommentsDeleteResponse()
