import uuid
from datetime import datetime

from app.shared.domain.permissions import Action


class Comment:
    """A remark someone left on a task. It belongs to the task's team through the task; hidden
    rather than removed when deleted, like tasks."""

    def __init__(
        self,
        task_id: uuid.UUID,
        author_id: uuid.UUID,
        body: str,
        created_at: datetime | None = None,
        id: uuid.UUID | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self.id = id if id is not None else uuid.uuid4()
        self.task_id = task_id
        self.author_id = author_id
        self.body = body
        self.created_at = created_at
        self.updated_at = updated_at
        self.deleted_at: datetime | None = None


def is_own_comment(comment: Comment, user_id: uuid.UUID) -> bool:
    """The user wrote the comment."""
    return comment.author_id == user_id


def action_to_delete(comment: Comment, user_id: uuid.UUID) -> Action:
    """What the user must be allowed to do to delete the comment: anyone may delete their own,
    only owners someone else's."""
    return Action.COMMENT_WRITE if is_own_comment(comment, user_id) else Action.COMMENT_DELETE_ANY
