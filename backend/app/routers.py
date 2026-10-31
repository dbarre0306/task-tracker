"""Explicit list of every slice's router — no autodiscovery."""

from fastapi import APIRouter

from app.features.health.api_test.endpoint import router as api_test
from app.features.health.liveness.endpoint import router as liveness
from app.features.health.readiness.endpoint import router as readiness

ROUTERS: list[APIRouter] = [
    liveness,
    readiness,
    api_test,
]
