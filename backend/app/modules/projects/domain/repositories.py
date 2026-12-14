import uuid
from typing import Protocol

from app.modules.projects.domain.project import Project


class ProjectRepository(Protocol):
    async def add(self, project: Project) -> None:
        """Persist the project so rows that refer to it can follow."""
        ...

    async def get(self, project_id: uuid.UUID) -> Project | None:
        """The project with this id, if there is one that is not deleted."""
        ...

    async def lock(self, project_id: uuid.UUID) -> Project | None:
        """Like `get`, but no one else can lock the project until this transaction ends.

        The project is reloaded, so what the caller reads is current, not what it saw earlier.
        """
        ...

    async def get_by_key(self, team_id: uuid.UUID, key: str) -> Project | None:
        """The team's project with this key, if it has one."""
        ...

    async def live_ids_in_team(self, team_id: uuid.UUID) -> list[uuid.UUID]:
        """The ids of the team's projects that are not deleted."""
        ...
