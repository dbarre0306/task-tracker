"""Routers of the projects module's slices."""

from fastapi import APIRouter

from app.modules.projects.features.create_project.rpc_endpoint import router as create_project
from app.modules.projects.features.delete_project.rpc_endpoint import router as delete_project
from app.modules.projects.features.get_project.rpc_endpoint import router as get_project
from app.modules.projects.features.list_projects.rpc_endpoint import router as list_projects
from app.modules.projects.features.rename_project.rpc_endpoint import router as rename_project

ROUTERS: list[APIRouter] = [
    create_project,
    delete_project,
    get_project,
    list_projects,
    rename_project,
]
