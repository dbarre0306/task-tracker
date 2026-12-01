"""Explicit list of every slice's router — no autodiscovery."""

from fastapi import APIRouter

from app.modules.auth.features.login.rpc_endpoint import router as auth_login
from app.modules.auth.features.logout.rpc_endpoint import router as auth_logout
from app.modules.auth.features.refresh.rpc_endpoint import router as auth_refresh
from app.modules.health.features.api_test.rpc_endpoint import router as api_test
from app.modules.health.features.liveness.endpoint import router as liveness
from app.modules.health.features.readiness.endpoint import router as readiness
from app.modules.orgs.features.add_member.rpc_endpoint import router as orgs_add_member
from app.modules.orgs.features.change_member_role.rpc_endpoint import (
    router as orgs_change_member_role,
)
from app.modules.orgs.features.create_org.rpc_endpoint import router as orgs_create
from app.modules.orgs.features.get_org.rpc_endpoint import router as orgs_info
from app.modules.orgs.features.list_members.rpc_endpoint import router as orgs_list_members
from app.modules.orgs.features.list_my_orgs.rpc_endpoint import router as orgs_list
from app.modules.orgs.features.remove_member.rpc_endpoint import router as orgs_remove_member
from app.modules.projects.features.create_project.rpc_endpoint import router as projects_create
from app.modules.projects.features.get_project.rpc_endpoint import router as projects_get
from app.modules.projects.features.list_projects.rpc_endpoint import router as projects_list
from app.modules.projects.features.rename_project.rpc_endpoint import router as projects_rename
from app.modules.registration.features.register.rpc_endpoint import router as auth_register
from app.modules.users.features.me.rpc_endpoint import router as users_me

ROUTERS: list[APIRouter] = [
    liveness,
    readiness,
    api_test,
    auth_register,
    auth_login,
    auth_refresh,
    auth_logout,
    users_me,
    orgs_create,
    orgs_list,
    orgs_info,
    orgs_list_members,
    orgs_add_member,
    orgs_change_member_role,
    orgs_remove_member,
    projects_create,
    projects_get,
    projects_list,
    projects_rename,
]
