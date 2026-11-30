from dataclasses import dataclass

from app.modules.orgs.domain.organization import Organization
from app.shared.domain.permissions import Role


@dataclass(frozen=True)
class OrgWithRole:
    """An organization together with the role one user holds in it."""

    org: Organization
    role: Role
