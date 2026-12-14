"""What the people list returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass, field
from typing import Protocol

from app.shared.domain.permissions import Role


@dataclass(frozen=True)
class PersonTeam:
    """A team the person is in, and their role there."""

    team_id: uuid.UUID
    name: str
    slug: str
    role: Role


@dataclass(frozen=True)
class Person:
    """Someone of the workspace, with the teams they are in (by name)."""

    user_id: uuid.UUID
    email: str
    full_name: str
    teams: list[PersonTeam] = field(default_factory=list)


class PeopleQuery(Protocol):
    async def list_for_workspace_of(
        self, user_id: uuid.UUID, *, text: str, limit: int
    ) -> tuple[list[Person], bool]:
        """The first `limit` active people of `user_id`'s workspace matching `text` (name or
        email, ignoring case; empty matches everyone), by name, and whether more follow."""
        ...

    async def count_workspace_of(self, user_id: uuid.UUID) -> int:
        """How many people `user_id`'s workspace has, counted as its cap counts them (inactive
        ones too, no search); 0 for an unknown user."""
        ...
