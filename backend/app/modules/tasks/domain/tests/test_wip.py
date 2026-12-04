import uuid

import pytest

from app.modules.tasks.domain.errors import WipLimitExceeded
from app.modules.tasks.domain.task import Task, TaskStatus
from app.modules.tasks.domain.wip import assignee_starting_work, ensure_can_start_task

ANN, BOB = uuid.uuid4(), uuid.uuid4()
TODO, DOING, DONE = TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.DONE


def _task(status: TaskStatus, assignee_id: uuid.UUID | None) -> Task:
    return Task(uuid.uuid4(), "API", 1, "T", uuid.uuid4(), status=status, assignee_id=assignee_id)


@pytest.mark.parametrize(
    ("before", "after", "starting"),
    [
        ((TODO, ANN), (DOING, ANN), ANN),  # started
        ((DONE, ANN), (DOING, ANN), ANN),  # reopened into progress
        ((DOING, ANN), (DOING, BOB), BOB),  # handed over while in progress
        ((TODO, None), (DOING, ANN), ANN),  # assigned and started at once
        ((DOING, ANN), (DOING, ANN), None),  # already Ann's work
        ((TODO, ANN), (DONE, ANN), None),  # not in progress
        ((TODO, ANN), (DOING, None), None),  # unassigned work is no one's
        ((DOING, ANN), (TODO, BOB), None),
    ],
)
def test_assignee_starting_work(
    before: tuple[TaskStatus, uuid.UUID | None],
    after: tuple[TaskStatus, uuid.UUID | None],
    starting: uuid.UUID | None,
) -> None:
    assert assignee_starting_work(_task(*before), *after) == starting


def test_a_task_may_start_below_the_limit() -> None:
    ensure_can_start_task(3, 2)


@pytest.mark.parametrize(("limit", "in_progress"), [(3, 3), (1, 1), (2, 5)])
def test_a_task_may_not_start_at_or_over_the_limit(limit: int, in_progress: int) -> None:
    with pytest.raises(WipLimitExceeded) as exc:
        ensure_can_start_task(limit, in_progress)

    assert exc.value.code == "wip_limit_exceeded"
    assert exc.value.details == {"wip_limit": limit, "in_progress": in_progress}


def test_the_message_names_the_count_and_the_limit() -> None:
    assert str(WipLimitExceeded(3, 3)) == (
        "The assignee already has 3 tasks in progress, and their limit is 3."
    )
    assert str(WipLimitExceeded(1, 1)) == (
        "The assignee already has 1 task in progress, and their limit is 1."
    )
