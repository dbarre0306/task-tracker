"""Routers of the read side's slices: explicit, no autodiscovery."""

from fastapi import APIRouter

from app.queries.audit.list_audit_log.rpc_endpoint import router as list_audit_log
from app.queries.comments.list_comments.rpc_endpoint import router as list_comments
from app.queries.dashboard.get_dashboard.rpc_endpoint import router as get_dashboard
from app.queries.projects.get_project.rpc_endpoint import router as get_project
from app.queries.projects.list_projects.rpc_endpoint import router as list_projects
from app.queries.tags.list_tags.rpc_endpoint import router as list_tags
from app.queries.tasks.get_board.rpc_endpoint import router as get_board
from app.queries.tasks.get_task.rpc_endpoint import router as get_task
from app.queries.tasks.get_task_by_key.rpc_endpoint import router as get_task_by_key
from app.queries.tasks.list_tasks.rpc_endpoint import router as list_tasks
from app.queries.teams.get_team.rpc_endpoint import router as get_team
from app.queries.teams.list_candidates.rpc_endpoint import router as list_candidates
from app.queries.teams.list_members.rpc_endpoint import router as list_members
from app.queries.teams.list_my_teams.rpc_endpoint import router as list_my_teams
from app.queries.users.list_people.rpc_endpoint import router as list_people
from app.queries.webhooks.list_deliveries.rpc_endpoint import router as list_deliveries
from app.queries.webhooks.list_webhooks.rpc_endpoint import router as list_webhooks

ROUTERS: list[APIRouter] = [
    list_audit_log,
    list_comments,
    get_dashboard,
    get_team,
    list_candidates,
    list_members,
    list_my_teams,
    get_project,
    list_projects,
    list_tags,
    get_board,
    get_task,
    get_task_by_key,
    list_tasks,
    list_people,
    list_webhooks,
    list_deliveries,
]
