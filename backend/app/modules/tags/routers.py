"""Routers of the tags module's slices."""

from fastapi import APIRouter

from app.modules.tags.features.create_tag.rpc_endpoint import router as create_tag

ROUTERS: list[APIRouter] = [create_tag]
