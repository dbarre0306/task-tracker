from dataclasses import dataclass

from app.modules.teams.domain.team import Team
from app.shared.domain.permissions import Role


@dataclass(frozen=True)
class TeamWithRole:
    """A team together with the role one user holds in it."""

    team: Team
    role: Role
