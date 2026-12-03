"""Tables owned by the tasks module."""

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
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
    # Optimistic locking: the mapper's version_id_col, bumped on every update.
    Column("version", Integer, nullable=False, server_default="1"),
    *timestamps(),
    Column("deleted_at", DateTime(timezone=True), nullable=True),
    UniqueConstraint("project_id", "number"),
)
