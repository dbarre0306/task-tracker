"""Routers of the tasks module's slices."""

from fastapi import APIRouter

from app.modules.tasks.features.create_task.rpc_endpoint import router as create_task

ROUTERS: list[APIRouter] = [create_task]
