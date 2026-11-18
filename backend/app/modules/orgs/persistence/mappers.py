from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.organization import Organization
from app.modules.orgs.persistence.tables import memberships, organizations
from app.persistence.metadata import mapper_registry

_started = False


def start_mappers() -> None:
    """Idempotently map the orgs module's entities."""
    global _started
    if _started:
        return
    _started = True
    mapper_registry.map_imperatively(Organization, organizations)
    mapper_registry.map_imperatively(Membership, memberships)
