import uuid
from typing import Protocol

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.organization import Organization


class OrganizationRepository(Protocol):
    def add(self, org: Organization) -> None: ...

    async def get(self, org_id: uuid.UUID) -> Organization | None: ...


class MembershipRepository(Protocol):
    def add(self, membership: Membership) -> None: ...

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> Membership | None: ...
