"""Routers of the teams module's slices."""

from fastapi import APIRouter

from app.modules.teams.features.add_member.rpc_endpoint import router as add_member
from app.modules.teams.features.change_member_role.rpc_endpoint import router as change_member_role
from app.modules.teams.features.create_team.rpc_endpoint import router as create_team
from app.modules.teams.features.remove_member.rpc_endpoint import router as remove_member
from app.modules.teams.features.set_member_wip_limit.rpc_endpoint import (
    router as set_member_wip_limit,
)

ROUTERS: list[APIRouter] = [
    create_team,
    add_member,
    change_member_role,
    remove_member,
    set_member_wip_limit,
]
