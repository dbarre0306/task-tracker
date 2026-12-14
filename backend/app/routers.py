"""Every module's routers, combined — explicit, no autodiscovery.

A module with HTTP slices lists them in its own `routers.py`; add a new module's list here.
The read side (`app/queries`) lists its own slices the same way.
"""

from fastapi import APIRouter

from app.modules.auth.routers import ROUTERS as AUTH_ROUTERS
from app.modules.comments.routers import ROUTERS as COMMENTS_ROUTERS
from app.modules.health.routers import ROUTERS as HEALTH_ROUTERS
from app.modules.projects.routers import ROUTERS as PROJECTS_ROUTERS
from app.modules.registration.routers import ROUTERS as REGISTRATION_ROUTERS
from app.modules.tags.routers import ROUTERS as TAGS_ROUTERS
from app.modules.tasks.routers import ROUTERS as TASKS_ROUTERS
from app.modules.teams.routers import ROUTERS as TEAMS_ROUTERS
from app.modules.users.routers import ROUTERS as USERS_ROUTERS
from app.modules.webhooks.routers import ROUTERS as WEBHOOKS_ROUTERS
from app.queries.routers import ROUTERS as QUERIES_ROUTERS

ROUTERS: list[APIRouter] = [
    *HEALTH_ROUTERS,
    *REGISTRATION_ROUTERS,
    *AUTH_ROUTERS,
    *USERS_ROUTERS,
    *TEAMS_ROUTERS,
    *PROJECTS_ROUTERS,
    *TAGS_ROUTERS,
    *TASKS_ROUTERS,
    *COMMENTS_ROUTERS,
    *WEBHOOKS_ROUTERS,
    *QUERIES_ROUTERS,
]
