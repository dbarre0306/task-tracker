"""The only part of the audit module other modules may import.

The FastAPI dependency lives in `app.modules.audit.api.dependencies` so that handlers and ports
stay framework-free.
"""

from app.modules.audit.api.protocol import AuditApi

__all__ = ["AuditApi"]
