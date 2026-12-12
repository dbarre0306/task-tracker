"""Routers of the comments module's slices."""

from fastapi import APIRouter

from app.modules.comments.features.add_comment.rpc_endpoint import router as add_comment

ROUTERS: list[APIRouter] = [add_comment]
