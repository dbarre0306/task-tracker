"""App-level wiring: map every module's entities onto its tables."""

import app.persistence.soft_delete  # noqa: F401  (registers the soft-delete ORM listener)
from app.modules.audit.persistence.mappers import start_mappers as start_audit_mappers
from app.modules.auth.persistence.mappers import start_mappers as start_auth_mappers
from app.modules.comments.persistence.mappers import start_mappers as start_comments_mappers
from app.modules.projects.persistence.mappers import start_mappers as start_projects_mappers
from app.modules.tags.persistence.mappers import start_mappers as start_tags_mappers
from app.modules.tasks.persistence.mappers import start_mappers as start_tasks_mappers
from app.modules.teams.persistence.mappers import start_mappers as start_teams_mappers
from app.modules.users.persistence.mappers import start_mappers as start_users_mappers
from app.modules.webhooks.persistence.mappers import start_mappers as start_webhooks_mappers
from app.modules.workspaces.persistence.mappers import start_mappers as start_workspaces_mappers


def start_mappers() -> None:
    """Idempotently map every module's entities."""
    start_workspaces_mappers()
    start_users_mappers()
    start_auth_mappers()
    start_teams_mappers()
    start_audit_mappers()
    start_webhooks_mappers()
    start_projects_mappers()
    start_tags_mappers()
    start_tasks_mappers()
    start_comments_mappers()
