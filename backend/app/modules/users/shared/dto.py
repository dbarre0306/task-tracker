"""Shared by the users slices; other modules get `UserDTO` re-exported by a local endpoint."""

import uuid

from pydantic import BaseModel, ConfigDict


class UserDTO(BaseModel):
    """What other modules may know about a user."""

    model_config = ConfigDict(frozen=True, from_attributes=True)

    id: uuid.UUID
    email: str
    full_name: str
    workspace_id: uuid.UUID
    is_active: bool
