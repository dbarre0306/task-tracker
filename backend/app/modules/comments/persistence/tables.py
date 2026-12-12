"""Tables owned by the comments module."""

from sqlalchemy import Column, DateTime, ForeignKey, Index, Table, Text, Uuid

from app.persistence.metadata import metadata, timestamps

comments = Table(
    "comments",
    metadata,
    Column("id", Uuid, primary_key=True),
    # Tasks are never hard-deleted; the cascade only keeps test clean-up simple.
    Column("task_id", Uuid, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False),
    Column("author_id", Uuid, ForeignKey("users.id"), nullable=False),
    Column("body", Text, nullable=False),
    *timestamps(),
    Column("deleted_at", DateTime(timezone=True), nullable=True),
    # A task's thread, oldest first.
    Index("ix_comments_task_id_created_at", "task_id", "created_at"),
)
