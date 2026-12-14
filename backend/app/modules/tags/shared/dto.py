"""Shared by the tags slices; other modules get `TagDTO` re-exported by a local endpoint."""

import uuid

from pydantic import BaseModel, ConfigDict


class TagDTO(BaseModel):
    """What other modules may know about a tag."""

    model_config = ConfigDict(frozen=True, from_attributes=True)

    id: uuid.UUID
    team_id: uuid.UUID
    name: str
    is_active: bool
