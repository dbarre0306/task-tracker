"""Routers of the registration module's slices."""

from fastapi import APIRouter

from app.modules.registration.features.register.rpc_endpoint import router as register

ROUTERS: list[APIRouter] = [register]
