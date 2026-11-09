"""Explicit list of every slice's router — no autodiscovery."""

from fastapi import APIRouter

from app.features.auth.login.endpoint import router as auth_login
from app.features.auth.logout.endpoint import router as auth_logout
from app.features.auth.me.endpoint import router as auth_me
from app.features.auth.refresh.endpoint import router as auth_refresh
from app.features.auth.register.endpoint import router as auth_register
from app.features.health.api_test.endpoint import router as api_test
from app.features.health.liveness.endpoint import router as liveness
from app.features.health.readiness.endpoint import router as readiness

ROUTERS: list[APIRouter] = [
    liveness,
    readiness,
    api_test,
    auth_register,
    auth_login,
    auth_refresh,
    auth_logout,
    auth_me,
]
