import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, StringConstraints

from app.shared.http.rpc import OkResponse, RpcRequest

MAX_COMMENT_LENGTH = 10_000
"""Long enough for a detailed note or a pasted log excerpt, short enough to read in a thread."""

CommentBody = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_COMMENT_LENGTH)
]


class CommentsAddRequest(RpcRequest):
    task_id: uuid.UUID
    body: CommentBody


class CommentOut(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    author_id: uuid.UUID
    body: str
    created_at: datetime


class CommentsAddResponse(OkResponse):
    comment: CommentOut
