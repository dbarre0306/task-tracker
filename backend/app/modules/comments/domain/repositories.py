import uuid
from typing import Protocol

from app.modules.comments.domain.comment import Comment


class CommentRepository(Protocol):
    async def add(self, comment: Comment) -> None:
        """Persist the comment."""
        ...

    async def get(self, comment_id: uuid.UUID) -> Comment | None:
        """The comment with this id, or None if there is none (deleted comments are not
        returned)."""
        ...
