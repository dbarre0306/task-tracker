"""Shared by the teams slices; other modules get `MembershipDTO` re-exported by a local endpoint."""

import uuid

from pydantic import BaseModel, ConfigDict

from app.shared.domain.permissions import Role


class MembershipDTO(BaseModel):
    """What other modules may know about a user's membership of a team."""

    model_config = ConfigDict(frozen=True, from_attributes=True)

    user_id: uuid.UUID
    team_id: uuid.UUID
    role: Role
    wip_limit: int | None
    """The most tasks the member may have in progress in the team at once; None means no limit."""


class RoleChangeDTO(BaseModel):
    """A member whose role was just set: who they are, their new and previous roles, and their
    WIP limit (None for no limit)."""

    model_config = ConfigDict(frozen=True)

    user_id: uuid.UUID
    email: str
    full_name: str
    role: Role
    previous_role: Role
    wip_limit: int | None
