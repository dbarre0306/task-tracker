from typing import Protocol


class HealthRepository(Protocol):
    async def ping(self) -> None:
        """Run a trivial query (SELECT 1); raises if the database is unreachable."""
