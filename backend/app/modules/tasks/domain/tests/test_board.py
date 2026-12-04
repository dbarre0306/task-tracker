import uuid
from datetime import UTC, datetime

from app.modules.tasks.domain.board import (
    Slot,
    columns_to_renumber,
    finished_since,
    move_on_board,
    repositioned,
)
from app.modules.tasks.domain.task import Task, TaskStatus

TODO, DOING = TaskStatus.TODO, TaskStatus.IN_PROGRESS
DONE, CANCELLED = TaskStatus.DONE, TaskStatus.CANCELLED
A, B, C, D, E = (uuid.uuid4() for _ in range(5))


def _column(*ids: uuid.UUID, start: int = 0) -> list[Slot]:
    return [Slot(tid, start + i) for i, tid in enumerate(ids)]


def _order(positions: dict[uuid.UUID, int], *ids: uuid.UUID) -> list[uuid.UUID]:
    return sorted(ids, key=lambda tid: positions[tid])


def test_moves_down_within_a_column() -> None:
    columns = {TODO: _column(A, B, C, D)}

    positions = move_on_board(columns, A, TODO, TODO, 2)

    assert positions == {B: 0, C: 1, A: 2, D: 3}


def test_moves_up_within_a_column() -> None:
    positions = move_on_board({TODO: _column(A, B, C, D)}, D, TODO, TODO, 0)

    assert _order(positions, A, B, C, D) == [D, A, B, C]


def test_moves_between_columns_closing_the_gap_and_opening_a_place() -> None:
    columns = {TODO: _column(A, B, C), DOING: _column(D, E)}

    positions = move_on_board(columns, B, TODO, DOING, 1)

    assert positions == {A: 0, C: 1, D: 0, B: 1, E: 2}


def test_an_index_past_the_bottom_means_the_bottom() -> None:
    columns = {TODO: _column(A), DOING: _column(D, E)}

    assert move_on_board(columns, A, TODO, DOING, 99)[A] == 2


def test_into_an_empty_column() -> None:
    columns = {TODO: _column(A, B), DOING: []}

    assert move_on_board(columns, A, TODO, DOING, 5) == {B: 0, A: 0}


def test_renumbers_gaps_and_ties_into_0_1_2() -> None:
    columns = {TODO: [Slot(A, 0), Slot(B, 0), Slot(C, 7)]}

    positions = move_on_board(columns, C, TODO, TODO, 2)

    assert positions == {A: 0, B: 1, C: 2}
    assert repositioned(columns, positions) == {B: 1, C: 2}


def test_repositioned_leaves_out_the_tasks_that_stay() -> None:
    columns = {TODO: _column(A, B, C, D)}

    assert repositioned(columns, move_on_board(columns, C, TODO, TODO, 1)) == {C: 1, B: 2}


def test_only_the_open_columns_are_renumbered() -> None:
    assert columns_to_renumber(TODO, DOING) == {TODO, DOING}
    assert columns_to_renumber(DOING, DONE) == {DOING}
    assert columns_to_renumber(DONE, TODO) == {TODO}
    assert columns_to_renumber(DONE, CANCELLED) == set()


def test_moving_to_done_closes_the_gap_and_gives_no_position() -> None:
    columns = {TODO: _column(A, B, C)}

    positions = move_on_board(columns, A, TODO, DONE, 0)

    assert positions == {B: 0, C: 1}
    assert repositioned(columns, positions) == {B: 0, C: 1}


def test_moving_from_done_inserts_into_the_open_column() -> None:
    columns = {TODO: _column(A, B)}

    assert move_on_board(columns, C, DONE, TODO, 1) == {A: 0, C: 1, B: 2}


def test_finished_tasks_stay_on_the_board_two_weeks() -> None:
    now = datetime(2027, 3, 15, tzinfo=UTC)
    assert finished_since(now) == datetime(2027, 3, 1, tzinfo=UTC)


def test_stamp_finished_sets_the_time_for_done_and_cancelled_only() -> None:
    now = datetime(2027, 3, 15, tzinfo=UTC)
    task = Task(uuid.uuid4(), "API", 1, "Fix", uuid.uuid4(), status=TaskStatus.CANCELLED)
    task.stamp_finished(now)
    assert task.finished_at == now
    task.status = TaskStatus.IN_PROGRESS
    task.stamp_finished(now)
    assert task.finished_at is None


def test_task_move_reports_only_what_changed() -> None:
    task = Task(uuid.uuid4(), "API", 1, "Fix", uuid.uuid4(), position=2)

    assert task.move(TODO, 2) == {}
    assert task.move(DOING, 2) == {"status": (TODO, DOING)}
    assert task.move(DOING, 0) == {"position": (2, 0)}
    assert task.move(DONE, None) == {"status": (DOING, DONE), "position": (0, None)}


def test_a_finished_task_has_no_position() -> None:
    task = Task(uuid.uuid4(), "API", 1, "Fix", uuid.uuid4(), status=DONE, position=3)

    assert task.position is None
