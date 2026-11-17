"""Explicit list of every slice's router — no autodiscovery."""

from fastapi import APIRouter

from app.modules.auth.features.login.endpoint import router as auth_login
from app.modules.auth.features.logout.endpoint import router as auth_logout
from app.modules.auth.features.refresh.endpoint import router as auth_refresh
from app.modules.health.features.api_test.endpoint import router as api_test
from app.modules.health.features.liveness.endpoint import router as liveness
from app.modules.health.features.readiness.endpoint import router as readiness
from app.modules.registration.features.register.endpoint import router as auth_register
from app.modules.users.features.me.endpoint import router as users_me

ROUTERS: list[APIRouter] = [
    liveness,
    readiness,
    api_test,
    auth_register,
    auth_login,
    auth_refresh,
    auth_logout,
    users_me,
]
