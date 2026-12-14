import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from app.modules.comments.domain.comment import Comment
from app.modules.comments.features.delete_comment import handler
from app.modules.comments.features.delete_comment.handler import DeleteComment
from app.modules.comments.features.delete_comment.unit_of_work import DeleteCommentUnitOfWork
from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.features.find_task.local_endpoint import TaskDTO
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Role
from tests.helpers.authz import authorize_as
from tests.helpers.uow import fake_uow

AUTHOR, OTHER = Actor(uuid.uuid4()), Actor(uuid.uuid4())
WHEN = datetime(2026, 12, 11, 9, 30, tzinfo=UTC)
PROJECT = ProjectDTO(id=uuid.uuid4(), team_id=uuid.uuid4(), key="API", name="Public API")
TASK = TaskDTO(id=uuid.uuid4(), project_id=PROJECT.id, key="API-7")


class FakeComments:
    def __init__(self, *comments: Comment) -> None:
        self.by_id = {c.id: c for c in comments}

    async def get(self, comment_id: uuid.UUID) -> Comment | None:
        return self.by_id.get(comment_id)


class Recorder:
    def __init__(self) -> None:
        self.calls: list[Any] = []

    async def __call__(self, **kwargs: Any) -> None:
        self.calls.append(kwargs)


async def _find_task(task_id: uuid.UUID) -> TaskDTO | None:
    return TASK if task_id == TASK.id else None


async def _find_project(project_id: uuid.UUID) -> ProjectDTO | None:
    return PROJECT if project_id == PROJECT.id else None


def _comment(task_id: uuid.UUID = TASK.id) -> Comment:
    return Comment(task_id, AUTHOR.user_id, "Looks good")


def _uow(role: Role | None, *comments: Comment) -> tuple[Recorder, DeleteCommentUnitOfWork]:
    audit = Recorder()
    uow = fake_uow(
        DeleteCommentUnitOfWork,
        comments=FakeComments(*comments),
        find_task=_find_task,
        find_project=_find_project,
        record_entry=audit,
        authorize=authorize_as(role),
    )
    return audit, uow


@pytest.mark.parametrize("role", list(Role))
async def test_anyone_deletes_their_own_comment_which_is_hidden_and_audited(role: Role) -> None:
    comment = _comment()
    audit, uow = _uow(role, comment)

    await handler.handle(DeleteComment(comment.id, WHEN), AUTHOR, uow)

    assert comment.deleted_at == WHEN
    assert audit.calls == [
        {
            "team_id": PROJECT.team_id,
            "actor_id": AUTHOR.user_id,
            "action": "comment.deleted",
            "entity_type": "comment",
            "entity_id": comment.id,
            "changes": {
                "before": {
                    "task": "API-7",
                    "author_id": str(AUTHOR.user_id),
                    "body": "Looks good",
                }
            },
        }
    ]


async def test_an_owner_deletes_someone_elses_comment() -> None:
    comment = _comment()
    audit, uow = _uow(Role.OWNER, comment)

    await handler.handle(DeleteComment(comment.id, WHEN), OTHER, uow)

    assert comment.deleted_at == WHEN
    assert audit.calls[0]["actor_id"] == OTHER.user_id


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_others_may_not_delete_someone_elses_comment(role: Role) -> None:
    comment = _comment()
    audit, uow = _uow(role, comment)

    with pytest.raises(PermissionDenied):
        await handler.handle(DeleteComment(comment.id, WHEN), OTHER, uow)

    assert (comment.deleted_at, audit.calls) == (None, [])


async def test_an_outsider_is_told_not_found() -> None:
    comment = _comment()
    audit, uow = _uow(None, comment)

    with pytest.raises(NotFound):
        await handler.handle(DeleteComment(comment.id, WHEN), AUTHOR, uow)

    assert (comment.deleted_at, audit.calls) == (None, [])


async def test_missing_comment_or_task_is_not_found() -> None:
    on_gone_task = _comment(task_id=uuid.uuid4())
    audit, uow = _uow(Role.OWNER, on_gone_task)

    with pytest.raises(NotFound):
        await handler.handle(DeleteComment(uuid.uuid4(), WHEN), AUTHOR, uow)
    with pytest.raises(NotFound):
        await handler.handle(DeleteComment(on_gone_task.id, WHEN), AUTHOR, uow)

    assert (on_gone_task.deleted_at, audit.calls) == (None, [])
