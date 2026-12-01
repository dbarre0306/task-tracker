"""Routers of the orgs module's slices."""

from fastapi import APIRouter

from app.modules.orgs.features.add_member.rpc_endpoint import router as add_member
from app.modules.orgs.features.change_member_role.rpc_endpoint import router as change_member_role
from app.modules.orgs.features.create_org.rpc_endpoint import router as create_org
from app.modules.orgs.features.get_org.rpc_endpoint import router as get_org
from app.modules.orgs.features.list_members.rpc_endpoint import router as list_members
from app.modules.orgs.features.list_my_orgs.rpc_endpoint import router as list_my_orgs
from app.modules.orgs.features.remove_member.rpc_endpoint import router as remove_member

ROUTERS: list[APIRouter] = [
    create_org,
    list_my_orgs,
    get_org,
    list_members,
    add_member,
    change_member_role,
    remove_member,
]
