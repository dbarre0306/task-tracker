"""Routers of the tasks module's slices."""

from fastapi import APIRouter

from app.modules.tasks.features.create_task.rpc_endpoint import router as create_task
from app.modules.tasks.features.delete_task.rpc_endpoint import router as delete_task
from app.modules.tasks.features.get_task.rpc_endpoint import router as get_task
from app.modules.tasks.features.get_task_by_key.rpc_endpoint import router as get_task_by_key
from app.modules.tasks.features.list_tasks.rpc_endpoint import router as list_tasks

ROUTERS: list[APIRouter] = [create_task, get_task, get_task_by_key, list_tasks, delete_task]
