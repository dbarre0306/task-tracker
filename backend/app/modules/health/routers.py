"""Routers of the health module's slices."""

from fastapi import APIRouter

from app.modules.health.features.api_test.rpc_endpoint import router as api_test
from app.modules.health.features.liveness.endpoint import router as liveness
from app.modules.health.features.readiness.endpoint import router as readiness

ROUTERS: list[APIRouter] = [liveness, readiness, api_test]
