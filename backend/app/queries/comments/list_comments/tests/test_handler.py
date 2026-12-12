import uuid
from datetime import UTC, datetime

import pytest

from app.modules.projects.features.find_project.local_endpoint import ProjectDTO
from app.modules.tasks.features.find_task.local_endpoint import TaskDTO
from app.queries.comments.list_comments import handler
from app.queries.comments.list_comments.handler import ListComments
from app.queries.comments.list_comments.model import Author, CommentItem
from app.queries.comments.list_comments.unit_of_work import ListCommentsUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())
PROJECT = ProjectDTO(id=uuid.uuid4(), org_id=uuid.uuid4(), key="API", name="Public API")
TASK = TaskDTO(id=uuid.uuid4(), project_id=PROJECT.id, key="API-7")
COMMENT = CommentItem(
    uuid.uuid4(), TASK.id, Author(ACTOR.user_id, "Ada"), "Hi", datetime(2026, 12, 11, tzinfo=UTC)
)


class FakeCommentList:
    def __init__(self) -> None:
        self.asked: list[tuple[uuid.UUID, int]] = []

    async def latest_for_task(
        self, task_id: uuid.UUID, limit: int
    ) -> tuple[list[CommentItem], bool]:
        self.asked.append((task_id, limit))
        return [COMMENT], True


async def _find_task(task_id: uuid.UUID) -> TaskDTO | None:
    return TASK if task_id == TASK.id else None


async def _find_project(project_id: uuid.UUID) -> ProjectDTO | None:
    return PROJECT if project_id == PROJECT.id else None


async def _no_project(project_id: uuid.UUID) -> ProjectDTO | None:
    return None


async def test_lists_the_tasks_latest_comments_for_a_reader(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    spy = stub_authorize(monkeypatch)
    comments = FakeCommentList()
    uow = fake_uow(
        ListCommentsUnitOfWork,
        comment_list=comments,
        find_task=_find_task,
        find_project=_find_project,
    )

    page = await handler.handle(ListComments(TASK.id, 20), ACTOR, uow)

    assert spy.calls == [(ACTOR, Action.ORG_READ, PROJECT.org_id)]
    assert comments.asked == [(TASK.id, 20)]
    assert (page.comments, page.has_more) == ([COMMENT], True)


async def test_missing_task_is_not_found_before_any_check(monkeypatch: pytest.MonkeyPatch) -> None:
    spy = stub_authorize(monkeypatch)
    comments = FakeCommentList()
    uow = fake_uow(
        ListCommentsUnitOfWork,
        comment_list=comments,
        find_task=_find_task,
        find_project=_find_project,
    )

    with pytest.raises(NotFound):
        await handler.handle(ListComments(uuid.uuid4(), 20), ACTOR, uow)

    assert (spy.calls, comments.asked) == ([], [])


async def test_task_in_a_deleted_project_is_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    spy = stub_authorize(monkeypatch)
    comments = FakeCommentList()
    uow = fake_uow(
        ListCommentsUnitOfWork,
        comment_list=comments,
        find_task=_find_task,
        find_project=_no_project,
    )

    with pytest.raises(NotFound):
        await handler.handle(ListComments(TASK.id, 20), ACTOR, uow)

    assert (spy.calls, comments.asked) == ([], [])


async def test_an_outsider_reads_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch, NotFound("organization"))
    comments = FakeCommentList()
    uow = fake_uow(
        ListCommentsUnitOfWork,
        comment_list=comments,
        find_task=_find_task,
        find_project=_find_project,
    )

    with pytest.raises(NotFound):
        await handler.handle(ListComments(TASK.id, 20), ACTOR, uow)

    assert comments.asked == []
