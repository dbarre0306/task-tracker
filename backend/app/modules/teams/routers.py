"""Routers of the teams module's slices.

`teams.changeMemberRole` and `teams.removeMember` live in `tasks`, which unassigns the
member's open tasks; their membership rules stay here, as local endpoints.
"""

from fastapi import APIRouter

from app.modules.teams.features.add_member.rpc_endpoint import router as add_member
from app.modules.teams.features.create_team.rpc_endpoint import router as create_team
from app.modules.teams.features.set_member_wip_limit.rpc_endpoint import (
    router as set_member_wip_limit,
)

ROUTERS: list[APIRouter] = [
    create_team,
    add_member,
    set_member_wip_limit,
]
