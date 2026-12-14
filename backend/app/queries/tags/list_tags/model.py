"""What the tag list returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from app.modules.tags.domain.tag import TagColor


class TagSort(StrEnum):
    """The columns the table can be sorted by."""

    NAME = "name"
    ACTIVE = "active"


class SortDirection(StrEnum):
    ASC = "asc"
    DESC = "desc"


class ActiveFilter(StrEnum):
    """Which tags to show by state."""

    ALL = "all"
    ACTIVE = "active"
    INACTIVE = "inactive"


@dataclass(frozen=True)
class TagListItem:
    """A tag as the list shows it."""

    id: uuid.UUID
    team_id: uuid.UUID
    name: str
    color: TagColor
    is_active: bool
    task_count: int = 0
    """How many live tasks, in live projects, have the tag: what deleting it would touch."""


class TagListQuery(Protocol):
    async def list_for_team(
        self,
        team_id: uuid.UUID,
        *,
        text: str,
        active: ActiveFilter,
        sort: TagSort,
        direction: SortDirection,
        limit: int,
    ) -> tuple[list[TagListItem], bool]:
        """The first `limit` of the team's tags in `active`'s state that match `text`, in order.

        `text`, when not empty, is matched ignoring case anywhere in the name. Names sort
        case-insensitively; sorting by `active` puts active tags first when ascending and then
        sorts by name, and the id breaks any tie, so the order never wobbles. Returns the tags
        and whether more follow them.
        """
        ...
