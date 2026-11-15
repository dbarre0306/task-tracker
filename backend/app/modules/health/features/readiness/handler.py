from app.modules.health.features.readiness.ports import ReadinessUoW


async def handle(uow: ReadinessUoW) -> bool:
    """Return True when the database answers, False otherwise."""
    try:
        await uow.ping()
    except Exception:
        return False
    return True
