import uuid

from pydantic import BaseModel

from app.shared.domain.permissions import Role


class OrgOut(BaseModel):
    """An organization and the caller's role in it."""

    id: uuid.UUID
    name: str
    slug: str
    role: Role
