import uuid
from collections.abc import Collection, Mapping

from sqlalchemy import bindparam, delete, func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.exc import StaleDataError

from app.modules.tasks.domain.board import Slot
from app.modules.tasks.domain.errors import TaskVersionConflict
from app.modules.tasks.domain.task import Task, TaskStatus
from app.modules.tasks.persistence.tables import task_tags, tasks


class SqlTaskRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, task: Task) -> None:
        self._session.add(task)
        await self._session.flush()

    async def get(self, task_id: uuid.UUID) -> Task | None:
        stmt = select(Task).where(tasks.c.id == task_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def lock(self, task_id: uuid.UUID) -> Task | None:
        stmt = (
            select(Task)
            .where(tasks.c.id == task_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def lock_columns(
        self, project_id: uuid.UUID, statuses: Collection[TaskStatus]
    ) -> dict[TaskStatus, list[Slot]]:
        # Core select on the table: the soft-delete listener doesn't apply, so filter by hand.
        # ORDER BY id makes Postgres lock the rows in that order (LockRows runs after the sort).
        stmt = (
            select(tasks.c.id, tasks.c.status, tasks.c.position, tasks.c.number)
            .where(
                tasks.c.project_id == project_id,
                tasks.c.status.in_([s.value for s in statuses]),
                tasks.c.deleted_at.is_(None),
            )
            .order_by(tasks.c.id)
            .with_for_update(of=tasks)
        )
        rows = sorted(
            (await self._session.execute(stmt)).all(), key=lambda r: (r.position, r.number)
        )
        columns: dict[TaskStatus, list[Slot]] = {status: [] for status in statuses}
        for task_id, status, position, _ in rows:
            columns[TaskStatus(status)].append(Slot(task_id, int(position)))
        return columns

    async def set_positions(self, positions: Mapping[uuid.UUID, int]) -> None:
        if not positions:
            return
        # A Core UPDATE, so the mapper's version_id_col doesn't bump the neighbours' versions.
        stmt = (
            update(tasks)
            .where(tasks.c.id == bindparam("task_id"))
            .values(position=bindparam("new_position"))
        )
        await self._session.execute(
            stmt, [{"task_id": tid, "new_position": p} for tid, p in positions.items()]
        )

    async def next_position(self, project_id: uuid.UUID, status: TaskStatus) -> int:
        stmt = select(func.coalesce(func.max(tasks.c.position) + 1, 0)).where(
            tasks.c.project_id == project_id,
            tasks.c.status == status.value,
            tasks.c.deleted_at.is_(None),
        )
        return int((await self._session.execute(stmt)).scalar_one())

    async def reload(self, task_id: uuid.UUID) -> Task | None:
        stmt = select(Task).where(tasks.c.id == task_id).execution_options(populate_existing=True)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def count_in_progress(
        self, assignee_id: uuid.UUID, project_ids: Collection[uuid.UUID]
    ) -> int:
        if not project_ids:
            return 0
        # Matches ix_tasks_in_progress_assignee_id. Core select: filter deleted rows by hand.
        stmt = select(func.count()).where(
            tasks.c.assignee_id == assignee_id,
            tasks.c.status == TaskStatus.IN_PROGRESS.value,
            tasks.c.deleted_at.is_(None),
            tasks.c.project_id.in_(list(project_ids)),
        )
        return int((await self._session.execute(stmt)).scalar_one())

    async def lock_open_assigned_to(
        self, assignee_id: uuid.UUID, project_ids: Collection[uuid.UUID]
    ) -> list[Task]:
        if not project_ids:
            return []
        # An ORM select: the soft-delete listener leaves deleted tasks out.
        stmt = (
            select(Task)
            .where(
                tasks.c.assignee_id == assignee_id,
                tasks.c.status.in_([s.value for s in TaskStatus if not s.is_finished]),
                tasks.c.project_id.in_(list(project_ids)),
            )
            .order_by(tasks.c.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return list((await self._session.execute(stmt)).scalars())

    async def tag_ids(self, task_id: uuid.UUID) -> frozenset[uuid.UUID]:
        stmt = select(task_tags.c.tag_id).where(task_tags.c.task_id == task_id)
        return frozenset((await self._session.execute(stmt)).scalars())

    async def replace_tags(self, task_id: uuid.UUID, tag_ids: frozenset[uuid.UUID]) -> None:
        await self._session.execute(delete(task_tags).where(task_tags.c.task_id == task_id))
        if tag_ids:
            rows = [{"task_id": task_id, "tag_id": tag_id} for tag_id in tag_ids]
            await self._session.execute(insert(task_tags), rows)

    async def save(self, task: Task) -> None:
        # The UPDATE matches the version that was read; zero rows means someone wrote in between.
        try:
            await self._session.flush()
        except StaleDataError as exc:
            raise TaskVersionConflict() from exc
