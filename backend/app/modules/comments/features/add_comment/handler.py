import uuid
from dataclasses import dataclass
from datetime import datetime

from app.modules.comments.domain.comment import Comment
from app.modules.comments.features.add_comment.events import (
    COMMENT_CREATED,
    comment_created_payload,
)
from app.modules.comments.features.add_comment.unit_of_work import AddCommentUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class AddComment:
    task_id: uuid.UUID
    body: str
    created_at: datetime


async def record_comment_created(
    uow: AddCommentUnitOfWork, actor: Actor, org_id: uuid.UUID, comment: Comment, task_key: str
) -> None:
    """Audit that the actor commented on the task."""
    await uow.record_entry(
        org_id=org_id,
        actor_id=actor.user_id,
        action="comment.created",
        entity_type="comment",
        entity_id=comment.id,
        changes={"after": {"task": task_key, "body": comment.body}},
    )


async def handle(cmd: AddComment, actor: Actor, uow: AddCommentUnitOfWork) -> Comment:
    """Add the actor's comment to the task, audited, and queue a "comment created" event.

    Every member of the task's org may comment, viewers included. A missing or deleted task, one
    in a deleted project and one in an org the actor is not in all give the same `NotFound`, so
    ids don't leak existence.
    """
    task = await uow.find_task(cmd.task_id)
    project = await uow.find_project(task.project_id) if task is not None else None
    if task is None or project is None:
        raise NotFound("organization")
    await uow.authorize(actor, Action.COMMENT_WRITE, org_id=project.org_id)
    comment = Comment(task.id, actor.user_id, cmd.body, created_at=cmd.created_at)
    await uow.comments.add(comment)
    await record_comment_created(uow, actor, project.org_id, comment, task.key)
    payload = comment_created_payload(comment, task.key)
    await uow.enqueue_event(project.org_id, COMMENT_CREATED, payload)
    return comment
