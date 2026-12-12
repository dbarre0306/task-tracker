"""Routers of the webhooks module's slices."""

from fastapi import APIRouter

from app.modules.webhooks.features.register_webhook.rpc_endpoint import router as register_webhook

ROUTERS: list[APIRouter] = [register_webhook]
