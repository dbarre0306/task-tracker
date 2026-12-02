"""Routers of the read side's slices: explicit, no autodiscovery."""

from fastapi import APIRouter

from app.queries.orgs.list_members.rpc_endpoint import router as list_members
from app.queries.tasks.get_task.rpc_endpoint import router as get_task
from app.queries.tasks.get_task_by_key.rpc_endpoint import router as get_task_by_key
from app.queries.tasks.list_tasks.rpc_endpoint import router as list_tasks

ROUTERS: list[APIRouter] = [list_members, get_task, get_task_by_key, list_tasks]
