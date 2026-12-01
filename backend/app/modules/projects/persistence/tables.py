"""Tables owned by the projects module."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Table, UniqueConstraint, Uuid

from app.persistence.metadata import metadata, timestamps

projects = Table(
    "projects",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("org_id", Uuid, ForeignKey("organizations.id"), nullable=False, index=True),
    Column("key", String(6), nullable=False),
    Column("name", String(80), nullable=False),
    Column("next_task_number", Integer, nullable=False, server_default="1"),
    *timestamps(),
    Column("deleted_at", DateTime(timezone=True), nullable=True),
    UniqueConstraint("org_id", "key"),
)
