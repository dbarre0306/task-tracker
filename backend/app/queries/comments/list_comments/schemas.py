import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.shared.http.rpc import OkResponse, RpcRequest


class CommentsListRequest(RpcRequest):
    """The task, and how many of its latest comments to send (1-500, default 20).

    A thread grows by asking again with a larger `limit`, like `tasks.board`'s columns.
    """

    task_id: uuid.UUID
    limit: int = Field(default=20, ge=1, le=500)


class CommentAuthorOut(BaseModel):
    id: uuid.UUID
    name: str


class CommentListItemOut(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    author: CommentAuthorOut
    body: str
    created_at: datetime


class CommentsListResponse(OkResponse):
    comments: list[CommentListItemOut]
    """The latest comments, oldest first."""
    has_more: bool
    """Older comments come before these: ask again with a larger `limit` to see them."""
