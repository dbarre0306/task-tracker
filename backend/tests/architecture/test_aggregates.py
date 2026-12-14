"""Every mapped entity is a DDD aggregate root, and roots refer to each other by id only.

A `relationship()` between two roots would let code reach one aggregate through another (lazy
loads, cascades, a change to two aggregates hiding in one `save`). Roots hold the other root's id
instead (`Task.project_id`, `Membership.user_id`) and a handler loads it through its own repository
or local endpoint; links such as a task's tags are id rows read and written by the owning root's
repository (`TaskRepository.tag_ids` / `replace_tags`).
"""

from sqlalchemy.orm import Mapper

from app.bootstrap import start_mappers
from app.persistence.metadata import mapper_registry


def mappers_with_relationships(mappers: frozenset[Mapper[object]]) -> list[str]:
    """`Entity.attribute` for every relationship any mapped entity declares."""
    return sorted(
        f"{mapper.class_.__name__}.{rel.key}" for mapper in mappers for rel in mapper.relationships
    )


def test_aggregate_roots_hold_ids_not_other_roots() -> None:
    start_mappers()
    assert mapper_registry.mappers, "no entity is mapped"
    assert mappers_with_relationships(mapper_registry.mappers) == []
