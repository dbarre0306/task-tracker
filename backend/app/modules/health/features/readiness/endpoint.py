from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.modules.health.features.readiness import handler
from app.modules.health.features.readiness.schemas import ReadinessResponse
from app.modules.health.persistence.unit_of_work import HealthSqlUnitOfWork, get_uow
from app.shared.http.errors import envelope

router = APIRouter()


@router.get("/readyz", response_model=ReadinessResponse, tags=["health"], operation_id="readyz")
async def readyz(uow: HealthSqlUnitOfWork = Depends(get_uow)) -> ReadinessResponse | JSONResponse:
    if await handler.handle(uow):
        return ReadinessResponse()
    return envelope(503, "database_unavailable", "Database is unavailable.")
