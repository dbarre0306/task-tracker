"""Shared by the tasks slices; other modules get `TaskDTO` re-exported by a local endpoint."""

import uuid

from pydantic import BaseModel, ConfigDict


class TaskDTO(BaseModel):
    """What other modules may know about a task."""

    model_config = ConfigDict(frozen=True, from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    key: str
