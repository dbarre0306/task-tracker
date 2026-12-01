"""Routers of the auth module's slices."""

from fastapi import APIRouter

from app.modules.auth.features.login.rpc_endpoint import router as login
from app.modules.auth.features.logout.rpc_endpoint import router as logout
from app.modules.auth.features.refresh.rpc_endpoint import router as refresh

ROUTERS: list[APIRouter] = [login, refresh, logout]
