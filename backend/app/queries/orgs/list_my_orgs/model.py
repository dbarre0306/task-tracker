"""What the caller's org list returns and how to ask for it, free of HTTP and SQL."""

import uuid
from dataclasses import dataclass
from typing import Protocol

from app.shared.domain.permissions import Role


@dataclass(frozen=True)
class OrgListItem:
    """An organization and the role the caller holds in it."""

    id: uuid.UUID
    name: str
    slug: str
    role: Role


class MyOrgsQuery(Protocol):
    async def list_for_user(
        self, user_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[OrgListItem], str]:
        """One page of the user's orgs with their role in each, ordered by (name, id).

        Returns the page and an opaque cursor for the next one, `""` on the last page.
        """
        ...
