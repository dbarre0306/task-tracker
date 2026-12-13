"""Shared by the workspaces slices; other modules get `WorkspaceDTO` re-exported by a local
endpoint."""

import uuid

from pydantic import BaseModel, ConfigDict


class WorkspaceDTO(BaseModel):
    """What other modules may know about a workspace."""

    model_config = ConfigDict(frozen=True, from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
