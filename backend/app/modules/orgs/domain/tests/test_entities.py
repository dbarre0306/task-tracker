import uuid

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.domain.organization import Organization
from app.shared.domain.permissions import Role


def test_organization_gets_an_id_and_keeps_its_fields() -> None:
    workspace_id = uuid.uuid4()
    org = Organization(name="Acme Inc", slug="acme-inc", workspace_id=workspace_id)

    assert isinstance(org.id, uuid.UUID)
    assert (org.name, org.slug, org.workspace_id) == ("Acme Inc", "acme-inc", workspace_id)


def test_membership_defaults_wip_limit_to_3() -> None:
    membership = Membership(user_id=uuid.uuid4(), org_id=uuid.uuid4(), role=Role.OWNER)

    assert membership.wip_limit == 3
    assert membership.role is Role.OWNER


def test_membership_allows_no_wip_limit() -> None:
    membership = Membership(uuid.uuid4(), uuid.uuid4(), Role.CONTRIBUTOR, wip_limit=None)

    assert membership.wip_limit is None


def test_entities_get_distinct_ids() -> None:
    workspace_id = uuid.uuid4()
    assert Organization("A", "aaa", workspace_id).id != Organization("A", "aaa", workspace_id).id
