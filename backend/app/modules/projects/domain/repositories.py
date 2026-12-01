import uuid
from typing import Protocol

from app.modules.projects.domain.project import Project


class ProjectRepository(Protocol):
    async def add(self, project: Project) -> None:
        """Persist the project so rows that refer to it can follow."""
        ...

    async def list_for_org(self, org_id: uuid.UUID) -> list[Project]:
        """The org's projects, alphabetical by key."""
        ...
