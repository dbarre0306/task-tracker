"""What opening a team returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class TeamDetail:
    """A team as opening it shows it."""

    id: uuid.UUID
    name: str
    slug: str


class TeamDetailQuery(Protocol):
    async def get(self, team_id: uuid.UUID) -> TeamDetail | None:
        """The team with this id, or None if there is none."""
        ...
