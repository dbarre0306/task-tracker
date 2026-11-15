from fastapi import APIRouter

from app.modules.health.features.liveness.schemas import LivenessResponse

router = APIRouter()


@router.get("/healthz", response_model=LivenessResponse, tags=["health"], operation_id="healthz")
async def healthz() -> LivenessResponse:
    return LivenessResponse()
