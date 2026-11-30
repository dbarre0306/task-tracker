import uuid
from dataclasses import dataclass

from app.shared.domain.permissions import Role


@dataclass(frozen=True)
class OrgMember:
    """A person in an organization: who they are and the role they hold there."""

    user_id: uuid.UUID
    email: str
    full_name: str
    role: Role
