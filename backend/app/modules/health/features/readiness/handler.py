from app.modules.health.features.readiness.unit_of_work import ReadinessUnitOfWork


async def handle(uow: ReadinessUnitOfWork) -> bool:
    """Return True when the database answers, False otherwise."""
    try:
        await uow.health.ping()
    except Exception:
        return False
    return True
