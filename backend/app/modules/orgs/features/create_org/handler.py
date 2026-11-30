from dataclasses import dataclass

from app.modules.audit.features.record_entry.local_endpoint import record_entry
from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.org_with_role import OrgWithRole
from app.modules.orgs.domain.organization import Organization
from app.modules.orgs.features.create_org.unit_of_work import CreateOrgUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.permissions import Role


@dataclass(frozen=True)
class CreateOrg:
    name: str
    slug: str


async def handle(cmd: CreateOrg, actor: Actor, uow: CreateOrgUnitOfWork) -> OrgWithRole:
    """Create the org with the actor as its owner, audited in the same transaction."""
    org = Organization(name=cmd.name, slug=cmd.slug)
    uow.organizations.add(org)
    uow.memberships.add(Membership(user_id=actor.user_id, org_id=org.id, role=Role.OWNER))
    # Flush so the audit entry's foreign keys resolve and a taken slug fails before it is written.
    await uow.flush()
    await record_entry(
        uow,
        org_id=org.id,
        actor_id=actor.user_id,
        action="org.created",
        entity_type="organization",
        entity_id=org.id,
        changes={"after": {"name": org.name, "slug": org.slug}},
    )
    return OrgWithRole(org, Role.OWNER)
