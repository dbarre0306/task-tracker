"""Tables owned by the users module."""

from sqlalchemy import Boolean, Column, ForeignKey, String, Table, Uuid, true

from app.persistence.metadata import metadata, timestamps

users = Table(
    "users",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("email", String(320), nullable=False, unique=True),
    Column("full_name", String(255), nullable=False),
    Column("workspace_id", Uuid, ForeignKey("workspaces.id"), nullable=False, index=True),
    Column("is_active", Boolean, nullable=False, server_default=true()),
    *timestamps(),
)
