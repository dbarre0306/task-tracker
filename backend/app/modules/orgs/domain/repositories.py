import uuid
from typing import Protocol

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.org_with_role import OrgWithRole
from app.modules.orgs.domain.organization import Organization


class OrganizationRepository(Protocol):
    def add(self, org: Organization) -> None: ...

    async def get(self, org_id: uuid.UUID) -> Organization | None: ...


class MembershipRepository(Protocol):
    def add(self, membership: Membership) -> None: ...

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> Membership | None: ...

    async def list_for_user(
        self, user_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[OrgWithRole], str]:
        """One page of the user's orgs ordered by (name, id).

        Returns the page and an opaque cursor for the next one, `""` on the last page.
        """
        ...
