"""Tables owned by the tasks module."""

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)

from app.persistence.metadata import metadata, timestamps

tasks = Table(
    "tasks",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("project_id", Uuid, ForeignKey("projects.id"), nullable=False, index=True),
    Column("number", Integer, nullable=False),
    Column("key", String(20), nullable=False),
    Column("title", String(200), nullable=False),
    Column("description", Text, nullable=False, server_default=""),
    Column("status", String(20), nullable=False, server_default="todo"),
    Column("priority", String(20), nullable=False, server_default="medium"),
    Column("reporter_id", Uuid, ForeignKey("users.id"), nullable=False),
    Column("assignee_id", Uuid, ForeignKey("users.id"), nullable=True, index=True),
    Column("due_date", Date, nullable=True),
    # The task's place in its status column on the board, 0 at the top (see tasks.move); null
    # when done or cancelled, columns ordered by finish time, latest first.
    Column("position", Integer, nullable=True),
    # When the task was last done or cancelled (null while open): old ones leave the board.
    Column("finished_at", DateTime(timezone=True), nullable=True),
    # Optimistic locking: the mapper's version_id_col, bumped on every update.
    Column("version", Integer, nullable=False, server_default="1"),
    *timestamps(),
    Column("deleted_at", DateTime(timezone=True), nullable=True),
    UniqueConstraint("project_id", "number"),
    CheckConstraint(
        "(position IS NULL) = (status IN ('done', 'cancelled'))", name="position_only_when_open"
    ),
    # A board column: the tasks of one status in a project.
    Index("ix_tasks_project_id_status", "project_id", "status"),
    # Someone's work in progress, counted against their WIP limit (see tasks.update/tasks.move).
    Index(
        "ix_tasks_in_progress_assignee_id",
        "assignee_id",
        postgresql_where=text("status = 'in_progress' AND deleted_at IS NULL"),
    ),
)

# A task's tags (Task ↔ Tag): one row per tag on a task. Tasks and tags are never hard-deleted;
# the cascades only keep test clean-up simple.
task_tags = Table(
    "task_tags",
    metadata,
    Column("task_id", Uuid, ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", Uuid, ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
    # The tasks that have a tag (the tag filter in tasks.list, coming next).
    Index("ix_task_tags_tag_id", "tag_id"),
)
