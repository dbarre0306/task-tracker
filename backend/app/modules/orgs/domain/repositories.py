import uuid
from typing import Protocol

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.organization import Organization


class OrganizationRepository(Protocol):
    async def add(self, org: Organization) -> None:
        """Persist the org so rows that refer to it can follow."""
        ...

    async def get(self, org_id: uuid.UUID) -> Organization | None: ...

    async def lock(self, org_id: uuid.UUID) -> bool:
        """Row-lock the org until this transaction ends; False if there is no such org.

        For a rule about the org as a whole that a count alone can't hold, like the cap on its
        tags: writes that take this lock first queue up, so each count sees the ones before it.
        It comes before every other lock (org → project → membership → tasks).
        """
        ...


class MembershipRepository(Protocol):
    async def add(self, membership: Membership) -> None:
        """Persist the membership so rows that refer to it can follow."""
        ...

    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> Membership | None: ...

    async def lock(self, user_id: uuid.UUID, org_id: uuid.UUID) -> Membership | None:
        """Like `get`, but no one else can lock the membership until this transaction ends.

        Writes that put a task in progress for the member take this lock before counting their
        work in progress, so two of them can't both pass the WIP-limit check. Lock order:
        project → membership → tasks. The membership is reloaded, so it is current.
        """
        ...

    async def owns_any_org(self, user_id: uuid.UUID) -> bool:
        """The user is an owner of at least one org (always one of their own workspace)."""
        ...

    async def remove(self, membership: Membership) -> None:
        """Delete the membership, ending the user's access to the org."""
        ...

    async def lock_owners(self, org_id: uuid.UUID) -> list[Membership]:
        """The org's owner memberships, row-locked until the transaction ends.

        Lock this before changing or removing an owner so two requests cannot both pass the
        "not the last owner" check and leave the org without one.
        """
        ...
