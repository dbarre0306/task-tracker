"""Shared by the projects slices; other modules get `ProjectDTO` re-exported by a local endpoint."""

import uuid

from pydantic import BaseModel, ConfigDict


class ProjectDTO(BaseModel):
    """What other modules may know about a project."""

    model_config = ConfigDict(frozen=True, from_attributes=True)

    id: uuid.UUID
    team_id: uuid.UUID
    key: str
    name: str
