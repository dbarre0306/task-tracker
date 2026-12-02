"""What opening an org returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class OrgDetail:
    """An organization as opening it shows it."""

    id: uuid.UUID
    name: str
    slug: str


class OrgDetailQuery(Protocol):
    async def get(self, org_id: uuid.UUID) -> OrgDetail | None:
        """The org with this id, or None if there is none."""
        ...
