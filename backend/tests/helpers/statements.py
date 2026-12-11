"""Count the SQL statements a block of code sends, to guard reads against N+1 queries."""

from collections.abc import Generator
from contextlib import contextmanager
from typing import Any

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession


class StatementCount:
    def __init__(self) -> None:
        self.value = 0


@contextmanager
def count_statements(session: AsyncSession) -> Generator[StatementCount]:
    """How many statements the session's engine runs inside the block."""
    engine = session.sync_session.get_bind().engine
    count = StatementCount()

    def counted(*_: Any) -> None:
        count.value += 1

    event.listen(engine, "before_cursor_execute", counted)
    try:
        yield count
    finally:
        event.remove(engine, "before_cursor_execute", counted)
