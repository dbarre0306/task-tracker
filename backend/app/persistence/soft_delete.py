"""Exclude rows with `deleted_at IS NOT NULL` from ORM SELECTs unless `include_deleted` is set."""

from sqlalchemy import event
from sqlalchemy.orm import ORMExecuteState, Session, with_loader_criteria

from app.persistence.metadata import mapper_registry


@event.listens_for(Session, "do_orm_execute")
def _filter_deleted(state: ORMExecuteState) -> None:
    if (
        not state.is_select
        or state.is_column_load
        or state.is_relationship_load
        or state.execution_options.get("include_deleted", False)
    ):
        return
    for mapper in mapper_registry.mappers:
        cls = mapper.class_
        if hasattr(cls, "deleted_at"):
            state.statement = state.statement.options(
                with_loader_criteria(cls, lambda c: c.deleted_at.is_(None), include_aliases=True)
            )
