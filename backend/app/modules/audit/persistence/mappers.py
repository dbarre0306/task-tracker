from app.modules.audit.domain.audit_entry import AuditEntry
from app.modules.audit.persistence.tables import audit_log
from app.persistence.metadata import mapper_registry

_started = False


def start_mappers() -> None:
    """Idempotently map the audit module's entities."""
    global _started
    if _started:
        return
    _started = True
    mapper_registry.map_imperatively(AuditEntry, audit_log)
