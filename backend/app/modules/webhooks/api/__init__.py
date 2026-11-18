"""The only part of the webhooks module other modules may import.

The FastAPI dependency lives in `app.modules.webhooks.api.dependencies` so that handlers and ports
stay framework-free.
"""

from app.modules.webhooks.api.protocol import WebhooksApi

__all__ = ["WebhooksApi"]
