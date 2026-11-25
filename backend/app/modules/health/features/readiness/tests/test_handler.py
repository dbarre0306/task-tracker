from app.modules.health.features.readiness import handler
from app.modules.health.features.readiness.unit_of_work import ReadinessUnitOfWork
from tests.helpers.uow import fake_uow


class FakeHealth:
    def __init__(self, error: Exception | None = None) -> None:
        self._error = error

    async def ping(self) -> None:
        if self._error:
            raise self._error


async def test_ready_when_db_answers() -> None:
    assert await handler.handle(fake_uow(ReadinessUnitOfWork, health=FakeHealth())) is True


async def test_not_ready_when_db_fails() -> None:
    uow = fake_uow(ReadinessUnitOfWork, health=FakeHealth(ConnectionError("down")))
    assert await handler.handle(uow) is False
