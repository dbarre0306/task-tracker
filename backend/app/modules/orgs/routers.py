"""Routers of the orgs module's slices."""

from fastapi import APIRouter

from app.modules.orgs.features.add_member.rpc_endpoint import router as add_member
from app.modules.orgs.features.change_member_role.rpc_endpoint import router as change_member_role
from app.modules.orgs.features.create_org.rpc_endpoint import router as create_org
from app.modules.orgs.features.remove_member.rpc_endpoint import router as remove_member
from app.modules.orgs.features.set_member_wip_limit.rpc_endpoint import (
    router as set_member_wip_limit,
)

ROUTERS: list[APIRouter] = [
    create_org,
    add_member,
    change_member_role,
    remove_member,
    set_member_wip_limit,
]
