import uuid
from typing import Protocol

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.org_with_role import OrgWithRole
from app.modules.orgs.domain.organization import Organization


class OrganizationRepository(Protocol):
    async def add(self, org: Organization) -> None:
        """Persist the org so rows that refer to it can follow."""
        ...

    async def get(self, org_id: uuid.UUID) -> Organization | None: ...


class MembershipRepository(Protocol):
    async def add(self, membership: Membership) -> None:
        """Persist the membership so rows that refer to it can follow."""
        ...

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> Membership | None: ...

    async def remove(self, membership: Membership) -> None:
        """Delete the membership, ending the user's access to the org."""
        ...

    async def list_for_user(
        self, user_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[OrgWithRole], str]:
        """One page of the user's orgs ordered by (name, id).

        Returns the page and an opaque cursor for the next one, `""` on the last page.
        """
        ...

    async def list_for_org(self, org_id: uuid.UUID) -> list[Membership]:
        """All memberships of the org, earliest joined first."""
        ...

    async def lock_owners(self, org_id: uuid.UUID) -> list[Membership]:
        """The org's owner memberships, row-locked until the transaction ends.

        Lock this before changing or removing an owner so two requests cannot both pass the
        "not the last owner" check and leave the org without one.
        """
        ...
