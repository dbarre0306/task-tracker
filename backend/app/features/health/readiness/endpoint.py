from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.features.health.readiness import handler
from app.features.health.readiness.schemas import ReadinessResponse
from app.persistence.unit_of_work import SqlUnitOfWork, get_uow
from app.shared.http.errors import envelope

router = APIRouter()


@router.get("/readyz", response_model=ReadinessResponse, tags=["health"], operation_id="readyz")
async def readyz(uow: SqlUnitOfWork = Depends(get_uow)) -> ReadinessResponse | JSONResponse:
    if await handler.handle(uow):
        return ReadinessResponse()
    return envelope(503, "database_unavailable", "Database is unavailable.")
