from datetime import UTC, datetime


def now() -> datetime:
    """Current UTC time. Used as a FastAPI dependency so tests can override it."""
    return datetime.now(UTC)
