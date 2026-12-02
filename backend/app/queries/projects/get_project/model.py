"""What opening a project returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ProjectDetail:
    """A project as opening it shows it."""

    id: uuid.UUID
    org_id: uuid.UUID
    key: str
    name: str


class ProjectDetailQuery(Protocol):
    async def get_by_key(self, org_id: uuid.UUID, key: str) -> ProjectDetail | None:
        """The org's project with this key, or None if it has none that is not deleted."""
        ...
