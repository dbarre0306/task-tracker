import uuid
from dataclasses import dataclass
from datetime import datetime

from app.modules.comments.domain.comment import Comment, action_to_delete
from app.modules.comments.features.delete_comment.unit_of_work import DeleteCommentUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound


@dataclass(frozen=True)
class DeleteComment:
    comment_id: uuid.UUID
    deleted_at: datetime


async def record_comment_deleted(
    uow: DeleteCommentUnitOfWork, actor: Actor, org_id: uuid.UUID, comment: Comment, task_key: str
) -> None:
    """Audit that the actor deleted the comment, keeping what it said."""
    await uow.record_entry(
        org_id=org_id,
        actor_id=actor.user_id,
        action="comment.deleted",
        entity_type="comment",
        entity_id=comment.id,
        changes={
            "before": {"task": task_key, "author_id": str(comment.author_id), "body": comment.body}
        },
    )


async def handle(cmd: DeleteComment, actor: Actor, uow: DeleteCommentUnitOfWork) -> None:
    """Hide the comment (the row is kept), audited.

    Anyone in the org may delete their own comment; only owners may delete someone else's. A
    missing or already deleted comment, one on a deleted task or in a deleted project, and one in
    an org the actor is not in all give the same `NotFound`, so ids don't leak existence.
    """
    comment = await uow.comments.get(cmd.comment_id)
    task = await uow.find_task(comment.task_id) if comment is not None else None
    project = await uow.find_project(task.project_id) if task is not None else None
    if comment is None or task is None or project is None:
        raise NotFound("organization")
    await uow.authorize(actor, action_to_delete(comment, actor.user_id), org_id=project.org_id)
    comment.deleted_at = cmd.deleted_at
    await record_comment_deleted(uow, actor, project.org_id, comment, task.key)
