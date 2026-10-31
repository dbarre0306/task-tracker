"""Imperative mapping of shared domain entities onto tables (registry.map_imperatively)."""

from sqlalchemy.orm import registry

from app.persistence.tables import metadata

mapper_registry = registry(metadata=metadata)

_started = False


def start_mappers() -> None:
    """Idempotently map every domain entity. Mappings are added story by story."""
    global _started
    if _started:
        return
    _started = True
