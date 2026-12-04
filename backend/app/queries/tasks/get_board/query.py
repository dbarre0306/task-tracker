"""Read side of the board: a project's live tasks with the names of their assignees.

Core selects on a `Table` bypass the ORM soft-delete listener, so deleted tasks are filtered here
by hand.
"""

import uuid
from collections.abc import Mapping
from datetime import datetime

from sqlalchemy import ColumnElement, RowMapping, case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.domain.task import TaskStatus
from app.modules.tasks.persistence.tables import tasks
from app.modules.users.persistence.tables import users
from app.queries.tasks.get_board.model import Assignee, BoardCard, ColumnCount

STATUS_RANK = case({s.value: rank for rank, s in enumerate(TaskStatus)}, value=tasks.c.status)
FINISHED = [s.value for s in TaskStatus if s.is_finished]
# Top to bottom within a column. Open columns are ordered by hand (their finished_at is null);
# done and cancelled have no positions (all null) and show the latest finished first.
COLUMN_ORDER = (tasks.c.position.asc(), tasks.c.finished_at.desc(), tasks.c.number)


def is_on_board(finished_since: datetime) -> ColumnElement[bool]:
    """The task is open, or was finished recently enough to still be on the board."""
    return or_(tasks.c.status.not_in(FINISHED), tasks.c.finished_at >= finished_since)


class SqlBoardQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def cards(
        self,
        project_id: uuid.UUID,
        limits: Mapping[TaskStatus, int],
        finished_since: datetime,
    ) -> list[BoardCard]:
        # Number each column's cards from the top, then keep each column's first `limit`.
        ranked = (
            select(
                tasks.c.id,
                tasks.c.number,
                tasks.c.key,
                tasks.c.title,
                tasks.c.status,
                tasks.c.priority,
                tasks.c.position,
                tasks.c.finished_at,
                tasks.c.assignee_id,
                users.c.full_name.label("assignee_name"),
                tasks.c.due_date,
                STATUS_RANK.label("status_rank"),
                func.row_number()
                .over(partition_by=tasks.c.status, order_by=COLUMN_ORDER)
                .label("place"),
            )
            .select_from(tasks.outerjoin(users, users.c.id == tasks.c.assignee_id))
            .where(
                tasks.c.project_id == project_id,
                tasks.c.deleted_at.is_(None),
                is_on_board(finished_since),
            )
            .subquery()
        )
        column_limit = case(
            {s.value: limits.get(s, 0) for s in TaskStatus}, value=ranked.c.status, else_=0
        )
        stmt = (
            select(ranked)
            .where(ranked.c.place <= column_limit)
            .order_by(ranked.c.status_rank, ranked.c.place)
        )
        rows = (await self._session.execute(stmt)).mappings().all()
        return [to_card(row) for row in rows]

    async def counts(
        self, project_id: uuid.UUID, finished_since: datetime
    ) -> dict[TaskStatus, ColumnCount]:
        on_board = is_on_board(finished_since)
        stmt = (
            select(
                tasks.c.status,
                func.count().filter(on_board).label("total"),
                func.count().filter(~on_board).label("older"),
            )
            .where(tasks.c.project_id == project_id, tasks.c.deleted_at.is_(None))
            .group_by(tasks.c.status)
        )
        found = {
            TaskStatus(row.status): ColumnCount(TaskStatus(row.status), row.total, row.older)
            for row in await self._session.execute(stmt)
        }
        return {s: found.get(s, ColumnCount(s, 0, 0)) for s in TaskStatus}


def to_card(row: RowMapping) -> BoardCard:
    """The row's task columns, with its two assignee columns grouped into an `Assignee`."""
    fields = dict(row)
    del fields["status_rank"], fields["place"]
    assignee_id, assignee_name = fields.pop("assignee_id"), fields.pop("assignee_name")
    assignee = Assignee(assignee_id, assignee_name) if assignee_id is not None else None
    return BoardCard(**fields, assignee=assignee)
