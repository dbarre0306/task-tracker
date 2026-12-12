"""Routers of the tags module's slices."""

from fastapi import APIRouter

from app.modules.tags.features.create_tag.rpc_endpoint import router as create_tag
from app.modules.tags.features.delete_tag.rpc_endpoint import router as delete_tag
from app.modules.tags.features.update_tag.rpc_endpoint import router as update_tag

ROUTERS: list[APIRouter] = [create_tag, update_tag, delete_tag]
