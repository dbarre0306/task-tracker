from app.modules.teams.domain.membership import Membership
from app.modules.teams.domain.team import Team
from app.modules.teams.persistence.tables import memberships, teams
from app.persistence.metadata import mapper_registry

_started = False


def start_mappers() -> None:
    """Idempotently map the teams module's entities."""
    global _started
    if _started:
        return
    _started = True
    mapper_registry.map_imperatively(Team, teams)
    mapper_registry.map_imperatively(Membership, memberships)
