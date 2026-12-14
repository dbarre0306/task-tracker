import uuid
from typing import Protocol

from app.modules.teams.domain.membership import Membership
from app.modules.teams.domain.team import Team


class TeamRepository(Protocol):
    async def add(self, team: Team) -> None:
        """Persist the team so rows that refer to it can follow."""
        ...

    async def get(self, team_id: uuid.UUID) -> Team | None: ...

    async def lock(self, team_id: uuid.UUID) -> bool:
        """Row-lock the team until this transaction ends; False if there is no such team.

        For a rule about the team as a whole that a count alone can't hold, like the cap on its
        tags: writes that take this lock first queue up, so each count sees the ones before it.
        It comes before every other lock (team → project → membership → tasks).
        """
        ...


class MembershipRepository(Protocol):
    async def add(self, membership: Membership) -> None:
        """Persist the membership so rows that refer to it can follow."""
        ...

    async def get(self, user_id: uuid.UUID, team_id: uuid.UUID) -> Membership | None: ...

    async def lock(self, user_id: uuid.UUID, team_id: uuid.UUID) -> Membership | None:
        """Like `get`, but no one else can lock the membership until this transaction ends.

        Writes that put a task in progress for the member take this lock before counting their
        work in progress, so two of them can't both pass the WIP-limit check. Lock order:
        project → membership → tasks. The membership is reloaded, so it is current.
        """
        ...

    async def owns_any_team(self, user_id: uuid.UUID) -> bool:
        """The user is an owner of at least one team (always one of their own workspace)."""
        ...

    async def remove(self, membership: Membership) -> None:
        """Delete the membership, ending the user's access to the team."""
        ...

    async def lock_owners(self, team_id: uuid.UUID) -> list[Membership]:
        """The team's owner memberships, row-locked until the transaction ends.

        Lock this before changing or removing an owner so two requests cannot both pass the
        "not the last owner" check and leave the team without one.
        """
        ...
