"""Shared by the orgs slices; other modules get `MembershipDTO` re-exported by a local endpoint."""

import uuid

from pydantic import BaseModel, ConfigDict

from app.shared.domain.permissions import Role


class MembershipDTO(BaseModel):
    """What other modules may know about a user's membership of an org."""

    model_config = ConfigDict(frozen=True, from_attributes=True)

    user_id: uuid.UUID
    org_id: uuid.UUID
    role: Role
    wip_limit: int | None
    """The most tasks the member may have in progress in the org at once; None means no limit."""
