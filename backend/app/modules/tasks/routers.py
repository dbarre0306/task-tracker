"""Routers of the tasks module's slices."""

from fastapi import APIRouter

from app.modules.tasks.features.change_member_role.rpc_endpoint import (
    router as change_member_role,
)
from app.modules.tasks.features.create_task.rpc_endpoint import router as create_task
from app.modules.tasks.features.delete_task.rpc_endpoint import router as delete_task
from app.modules.tasks.features.move_task.rpc_endpoint import router as move_task
from app.modules.tasks.features.remove_member.rpc_endpoint import router as remove_member
from app.modules.tasks.features.set_task_tags.rpc_endpoint import router as set_task_tags
from app.modules.tasks.features.update_task.rpc_endpoint import router as update_task

ROUTERS: list[APIRouter] = [
    create_task,
    delete_task,
    move_task,
    set_task_tags,
    update_task,
    # Team membership changes: they live here because they take people off their tasks.
    change_member_role,
    remove_member,
]
