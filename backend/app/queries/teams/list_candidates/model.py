"""What the candidate list returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Candidate:
    """Someone of the team's workspace who could be added to it."""

    user_id: uuid.UUID
    email: str
    full_name: str


class CandidateListQuery(Protocol):
    async def list_for_team(
        self, team_id: uuid.UUID, *, text: str, limit: int
    ) -> tuple[list[Candidate], bool]:
        """The first `limit` active users of the team's workspace who are not in the team and
        match `text` (name or email, ignoring case; empty matches everyone), by name, and
        whether more follow."""
        ...
