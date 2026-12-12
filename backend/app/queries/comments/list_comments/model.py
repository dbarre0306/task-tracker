"""What a task's comment thread returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class Author:
    """Who wrote a comment: the id, and the name a screen shows."""

    id: uuid.UUID
    name: str


@dataclass(frozen=True)
class CommentItem:
    """A comment as the thread shows it, its author already joined in."""

    id: uuid.UUID
    task_id: uuid.UUID
    author: Author
    body: str
    created_at: datetime


class CommentListQuery(Protocol):
    async def latest_for_task(
        self, task_id: uuid.UUID, limit: int
    ) -> tuple[list[CommentItem], bool]:
        """The task's latest `limit` live comments, oldest first, and whether older ones exist.

        Comments made at the same moment keep a fixed order (by id), so the thread never wobbles.
        """
        ...
