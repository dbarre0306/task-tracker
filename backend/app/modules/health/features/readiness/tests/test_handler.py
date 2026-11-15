from app.modules.health.features.readiness import handler


class FakeUoW:
    def __init__(self, error: Exception | None = None) -> None:
        self._error = error

    async def ping(self) -> None:
        if self._error:
            raise self._error


async def test_ready_when_db_answers() -> None:
    assert await handler.handle(FakeUoW()) is True


async def test_not_ready_when_db_fails() -> None:
    assert await handler.handle(FakeUoW(ConnectionError("down"))) is False
