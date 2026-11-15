"""The single MetaData shared by every module's tables, plus the timestamp column helper."""

from typing import Any

from sqlalchemy import Column, DateTime, MetaData, func
from sqlalchemy.orm import registry

# Constraint-name templates keyed by type: ix = index, uq = unique, ck = check,
# fk = foreign key, pk = primary key.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata = MetaData(naming_convention=NAMING_CONVENTION)

# Every module maps its entities through this one registry (soft_delete.py scans it).
mapper_registry = registry(metadata=metadata)


def timestamps() -> tuple[Column[Any], Column[Any]]:
    return (
        Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
        Column(
            "updated_at",
            DateTime(timezone=True),
            nullable=False,
            server_default=func.now(),
            onupdate=func.now(),
        ),
    )
