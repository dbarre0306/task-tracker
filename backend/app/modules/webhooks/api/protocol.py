from typing import Protocol


class WebhooksApi(Protocol):
    """Calls other modules may make on `webhooks`. Never commits: the request's session does."""
