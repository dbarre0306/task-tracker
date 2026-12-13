import uuid
from dataclasses import dataclass

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.org_with_role import OrgWithRole
from app.modules.orgs.domain.organization import Organization
from app.modules.orgs.features.create_org.unit_of_work import CreateOrgUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import AuthError
from app.shared.domain.permissions import Role


@dataclass(frozen=True)
class CreateOrg:
    name: str
    slug: str


async def handle(cmd: CreateOrg, actor: Actor, uow: CreateOrgUnitOfWork) -> OrgWithRole:
    """Create the org in the actor's workspace with the actor as its owner, audited in the same
    transaction. The slug only has to be unique within that workspace."""
    org = Organization(name=cmd.name, slug=cmd.slug, workspace_id=await workspace_of(uow, actor))
    await uow.organizations.add(org)
    await uow.memberships.add(Membership(user_id=actor.user_id, org_id=org.id, role=Role.OWNER))
    await uow.record_entry(
        org_id=org.id,
        actor_id=actor.user_id,
        action="org.created",
        entity_type="organization",
        entity_id=org.id,
        changes={"after": {"name": org.name, "slug": org.slug}},
    )
    return OrgWithRole(org, Role.OWNER)


async def workspace_of(uow: CreateOrgUnitOfWork, actor: Actor) -> uuid.UUID:
    """The id of the workspace the actor belongs to (a token for a vanished user is refused)."""
    user = await uow.get_user(actor.user_id)
    if user is None:
        raise AuthError("invalid_auth")
    return user.workspace_id
