from typing import Protocol

from app.modules.comments.domain.comment import Comment


class CommentRepository(Protocol):
    async def add(self, comment: Comment) -> None:
        """Persist the comment."""
        ...
