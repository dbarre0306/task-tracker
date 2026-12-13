"""Routers of the webhooks module's slices."""

from fastapi import APIRouter

from app.modules.webhooks.features.delete_webhook.rpc_endpoint import router as delete_webhook
from app.modules.webhooks.features.enable_webhook.rpc_endpoint import router as enable_webhook
from app.modules.webhooks.features.register_webhook.rpc_endpoint import router as register_webhook

ROUTERS: list[APIRouter] = [register_webhook, delete_webhook, enable_webhook]
