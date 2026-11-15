"""The only part of the auth module other modules may import.

The FastAPI dependency lives in `app.modules.auth.api.dependencies` so that handlers and ports
stay framework-free.
"""

from app.modules.auth.api.protocol import AuthApi

__all__ = ["AuthApi"]
