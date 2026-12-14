"""What the project list returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class ProjectSort(StrEnum):
    """The columns the table can be sorted by."""

    KEY = "key"
    NAME = "name"


class SortDirection(StrEnum):
    ASC = "asc"
    DESC = "desc"


@dataclass(frozen=True)
class ProjectListItem:
    """A project as the list shows it."""

    id: uuid.UUID
    team_id: uuid.UUID
    key: str
    name: str


class ProjectListQuery(Protocol):
    async def list_for_team(
        self,
        team_id: uuid.UUID,
        *,
        text: str,
        sort: ProjectSort,
        direction: SortDirection,
        limit: int,
    ) -> tuple[list[ProjectListItem], bool]:
        """The first `limit` of the team's live projects that match `text`, in that order.

        `text`, when not empty, is matched ignoring case anywhere in the key or name. Names sort
        case-insensitively; ties break on the key, so the order never wobbles. Returns the
        projects and whether more follow them.
        """
        ...
