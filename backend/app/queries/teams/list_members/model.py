"""What the member list returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from typing import Protocol

from app.shared.domain.permissions import Role


@dataclass(frozen=True)
class Member:
    """A person in a team: who they are, the role they hold there, their WIP limit (None for no
    limit) and how many open tasks (to do, in progress) they have in the team's live projects:
    the ones they would lose if removed or made a viewer."""

    user_id: uuid.UUID
    email: str
    full_name: str
    role: Role
    wip_limit: int | None
    open_tasks: int = 0


class MemberListQuery(Protocol):
    async def list_for_team(self, team_id: uuid.UUID) -> list[Member]:
        """Every member of the team with their user details, earliest joined first.

        Memberships join to their user in one statement; a membership always has a user because
        `memberships.user_id` is a foreign key.
        """
        ...
