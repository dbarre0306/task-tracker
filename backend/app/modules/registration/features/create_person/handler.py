from dataclasses import dataclass

from app.modules.registration.domain.login_email import login_email, numbered_emails
from app.modules.registration.domain.people import MAX_PEOPLE_PER_WORKSPACE, is_at_people_limit
from app.modules.registration.features.create_person.unit_of_work import CreatePersonUnitOfWork
from app.modules.users.features.get_user.local_endpoint import UserDTO
from app.shared.actor import Actor
from app.shared.domain.errors import DomainValidationError, NotFound, PermissionDenied


@dataclass(frozen=True)
class CreatePerson:
    full_name: str  # already trimmed


async def handle(cmd: CreatePerson, actor: Actor, uow: CreatePersonUnitOfWork) -> UserDTO:
    """Add a person to the actor's workspace, signing in with the actor's password.

    Only someone who owns a team may. The address is made like the visitor's
    (`jsmith@blueharbor.test`), numbered when taken (`jsmith2@...`). The person starts in no
    team: a team owner adds them with `teams.addMember`. Not audited, as the audit log is per team.
    """
    creator = await uow.get_user(actor.user_id)
    if creator is None or not await uow.owns_a_team(actor.user_id):
        raise PermissionDenied()
    # Taken before counting and picking the address, so concurrent creates queue up.
    workspace = await uow.lock_workspace(creator.workspace_id)
    if workspace is None:
        raise NotFound("workspace")
    if is_at_people_limit(await uow.count_users(workspace.id)):
        raise DomainValidationError(
            "people_limit_reached",
            f"A workspace can have at most {MAX_PEOPLE_PER_WORKSPACE} people.",
        )
    email = await free_login_email(uow, cmd.full_name, workspace.slug)
    person = await uow.create_user(email, cmd.full_name, workspace.id)
    await uow.copy_password_credential(creator.id, person.id, person.email)
    return person


async def free_login_email(uow: CreatePersonUnitOfWork, full_name: str, slug: str) -> str:
    """The first of the person's login addresses that nobody has yet."""
    for email in numbered_emails(login_email(full_name, slug)):
        if await uow.get_user_by_email(email) is None:
            return email
    raise AssertionError("numbered_emails never ends")
