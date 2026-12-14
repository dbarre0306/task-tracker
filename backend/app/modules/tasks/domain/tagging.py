"""Which tags a task may be given: pure rules, used by tasks.setTags."""

import uuid
from collections.abc import Iterable
from dataclasses import dataclass

# Most tags one task can have.
MAX_TAGS_PER_TASK = 20


@dataclass(frozen=True)
class TagInfo:
    """What the rules need to know about a tag the task would get."""

    id: uuid.UUID
    is_active: bool


def unknown_tag_ids(wanted: frozenset[uuid.UUID], found: Iterable[TagInfo]) -> frozenset[uuid.UUID]:
    """The wanted ids that are not tags of the task's team."""
    return wanted - {t.id for t in found}


def inactive_tags_added(
    current: frozenset[uuid.UUID], found: Iterable[TagInfo]
) -> frozenset[uuid.UUID]:
    """The inactive tags the task would newly get; one it already has may stay."""
    return frozenset(t.id for t in found if not t.is_active and t.id not in current)
