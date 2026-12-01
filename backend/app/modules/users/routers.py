"""Routers of the users module's slices."""

from fastapi import APIRouter

from app.modules.users.features.me.rpc_endpoint import router as me

ROUTERS: list[APIRouter] = [me]
