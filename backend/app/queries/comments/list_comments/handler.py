import uuid
from dataclasses import dataclass

from app.queries.comments.list_comments.model import CommentItem
from app.queries.comments.list_comments.unit_of_work import ListCommentsUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action


@dataclass(frozen=True)
class ListComments:
    task_id: uuid.UUID
    limit: int


@dataclass(frozen=True)
class CommentPage:
    comments: list[CommentItem]
    has_more: bool
    """Older comments come before these."""


async def handle(cmd: ListComments, actor: Actor, uow: ListCommentsUnitOfWork) -> CommentPage:
    """The task's latest `limit` comments, oldest first, for anyone in its project's org.

    A missing or deleted task, one in a deleted project and one in an org the actor is not in
    all give the same `NotFound`, so ids don't leak existence.
    """
    task = await uow.find_task(cmd.task_id)
    project = await uow.find_project(task.project_id) if task is not None else None
    if task is None or project is None:
        raise NotFound("organization")
    await uow.authorize(actor, Action.ORG_READ, org_id=project.org_id)
    comments, has_more = await uow.comment_list.latest_for_task(task.id, cmd.limit)
    return CommentPage(comments, has_more)
