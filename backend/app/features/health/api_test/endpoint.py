from fastapi import APIRouter

from app.features.health.api_test import handler
from app.features.health.api_test.schemas import ApiTestRequest, ApiTestResponse
from app.shared.http.rpc import rpc_method

router = APIRouter()


@rpc_method(router, "api.test", response_model=ApiTestResponse)
async def api_test(body: ApiTestRequest) -> ApiTestResponse:
    return ApiTestResponse(args=handler.handle(body.model_dump()))
