"""What the member list returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from typing import Protocol

from app.shared.domain.permissions import Role


@dataclass(frozen=True)
class Member:
    """A person in an organization: who they are, the role they hold there and their WIP limit
    (None for no limit)."""

    user_id: uuid.UUID
    email: str
    full_name: str
    role: Role
    wip_limit: int | None


class MemberListQuery(Protocol):
    async def list_for_org(self, org_id: uuid.UUID) -> list[Member]:
        """Every member of the org with their user details, earliest joined first.

        Memberships join to their user in one statement; a membership always has a user because
        `memberships.user_id` is a foreign key.
        """
        ...
