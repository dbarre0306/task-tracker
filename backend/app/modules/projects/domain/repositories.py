import uuid
from typing import Protocol

from app.modules.projects.domain.project import Project


class ProjectRepository(Protocol):
    async def add(self, project: Project) -> None:
        """Persist the project so rows that refer to it can follow."""
        ...

    async def get_by_key(self, org_id: uuid.UUID, key: str) -> Project | None:
        """The org's project with this key, if it has one."""
        ...

    async def list_for_org(
        self, org_id: uuid.UUID, *, limit: int, cursor: str | None
    ) -> tuple[list[Project], str]:
        """One page of the org's projects, alphabetical by key.

        Returns the page and an opaque cursor for the next one, `""` on the last page.
        """
        ...
