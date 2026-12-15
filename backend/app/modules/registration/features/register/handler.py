from dataclasses import dataclass
from datetime import datetime

from app.modules.registration.domain.login_email import login_email
from app.modules.registration.domain.sample_workspace import (
    SAMPLE_TEAMS,
    Teammate,
    TeamSpec,
    planned_team_tasks,
    teammates,
)
from app.modules.registration.features.register.unit_of_work import RegisterUnitOfWork
from app.modules.users.features.get_user_by_email.local_endpoint import UserDTO
from app.shared.domain.errors import DomainValidationError
from app.shared.domain.permissions import Role


@dataclass(frozen=True)
class Register:
    full_name: str  # already trimmed
    workspace_name: str  # already trimmed
    password: str


async def handle(cmd: Register, uow: RegisterUnitOfWork, now: datetime) -> UserDTO:
    """Open a workspace for a new visitor and return their account.

    The visitor signs in as their first initial and last name at the workspace
    (`dbarre@blueharbor.test`). The workspace starts with its own copies of the sample teams,
    owned by the visitor, with fictional colleagues who sign in with the same password (so the
    visitor can see the app as a contributor or a viewer) and a few weeks' worth of tasks.
    Nothing is shared with any other workspace. All in the request's one transaction.
    """
    workspace = await uow.create_workspace(cmd.workspace_name)
    email = login_email(cmd.full_name, workspace.slug)
    if await uow.get_user_by_email(email) is not None:
        # Only an account from before workspaces can hold an address on a new workspace's domain.
        raise DomainValidationError("workspace_taken", "That workspace name is already taken.")
    owner = await uow.create_user(email, cmd.full_name, workspace.id)
    people = teammates(email, workspace.slug)
    users = {t.email: await uow.create_user(t.email, t.full_name, workspace.id) for t in people}
    logins = [(u.id, u.email) for u in (owner, *users.values())]
    await uow.create_password_credentials(logins, cmd.password)
    for team in SAMPLE_TEAMS:
        members = [t for t in people if t.team_slug == team.slug]
        await set_up_sample_team(uow, team, owner, members, users, now)
    return owner


async def set_up_sample_team(
    uow: RegisterUnitOfWork,
    spec: TeamSpec,
    owner: UserDTO,
    members: list[Teammate],
    users: dict[str, UserDTO],
    now: datetime,
) -> None:
    """Create the team owned by the visitor, add its people and tags, and fill its projects
    with tasks."""
    team_id = await uow.create_team(owner.id, spec.name, spec.slug)
    for member in members:
        await uow.add_member(owner.id, team_id, users[member.email].id, member.role)
    tag_ids = await uow.create_sample_tags(owner.id, team_id, spec.tags)
    workers = [owner.id] + [users[m.email].id for m in members if m.role is not Role.VIEWER]
    plans = planned_team_tasks(spec, workers, now.date(), now)
    for project in spec.projects:
        project_id = await uow.create_project(owner.id, team_id, project.name, project.key)
        await uow.create_sample_tasks(owner.id, project_id, plans[project.key], tag_ids)
