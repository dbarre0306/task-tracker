"""What the project list returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ProjectListItem:
    """A project as the list shows it."""

    id: uuid.UUID
    org_id: uuid.UUID
    key: str
    name: str


class ProjectListQuery(Protocol):
    async def list_for_org(
        self, org_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[ProjectListItem], str]:
        """One page of the org's projects that are not deleted, alphabetical by key.

        Returns the page and an opaque cursor for the next one, `""` on the last page.
        """
        ...
