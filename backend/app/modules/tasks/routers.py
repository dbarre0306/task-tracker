"""Routers of the tasks module's slices."""

from fastapi import APIRouter

from app.modules.tasks.features.create_task.rpc_endpoint import router as create_task
from app.modules.tasks.features.get_task.rpc_endpoint import router as get_task

ROUTERS: list[APIRouter] = [create_task, get_task]
