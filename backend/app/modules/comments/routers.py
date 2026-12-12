"""Routers of the comments module's slices."""

from fastapi import APIRouter

from app.modules.comments.features.add_comment.rpc_endpoint import router as add_comment
from app.modules.comments.features.delete_comment.rpc_endpoint import router as delete_comment

ROUTERS: list[APIRouter] = [add_comment, delete_comment]
