"""Tables owned by the workspaces module."""

from sqlalchemy import Column, String, Table, Uuid

from app.persistence.metadata import metadata, timestamps

workspaces = Table(
    "workspaces",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("name", String(80), nullable=False),
    Column("slug", String(40), nullable=False, unique=True),
    *timestamps(),
)
