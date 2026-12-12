from typing import Any

from app.modules.comments.domain.comment import Comment

COMMENT_CREATED = "comment.created"


def comment_created_payload(comment: Comment, task_key: str) -> dict[str, Any]:
    """The JSON body of a "comment created" webhook: the comment, and the task it is on."""
    created_at = comment.created_at.isoformat() if comment.created_at is not None else None
    return {
        "id": str(comment.id),
        "task_id": str(comment.task_id),
        "task_key": task_key,
        "author_id": str(comment.author_id),
        "body": comment.body,
        "created_at": created_at,
    }
