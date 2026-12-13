import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.orgs.domain.membership import Membership
from app.modules.orgs.persistence.tables import memberships
from app.shared.domain.permissions import Role
from tests.helpers.db import (
    insert_membership,
    insert_organization,
    insert_user,
    insert_workspace,
)

pytestmark = pytest.mark.db


async def test_duplicate_slug_in_a_workspace_violates_uq_organizations_workspace_id_slug(
    db_session: AsyncSession,
) -> None:
    await insert_organization(db_session, slug="taken-slug")

    with pytest.raises(IntegrityError, match="uq_organizations_workspace_id_slug"):
        await insert_organization(db_session, slug="taken-slug")


async def test_another_workspace_may_reuse_a_slug(db_session: AsyncSession) -> None:
    other = await insert_workspace(db_session)
    await insert_organization(db_session, slug="taken-slug")

    org = await insert_organization(db_session, slug="taken-slug", workspace_id=other.id)

    assert org.workspace_id == other.id


async def test_duplicate_membership_violates_uq_memberships_user_id_org_id(
    db_session: AsyncSession,
) -> None:
    user = await insert_user(db_session)
    org = await insert_organization(db_session)
    await insert_membership(db_session, user.id, org.id)

    with pytest.raises(IntegrityError, match="uq_memberships_user_id_org_id"):
        await insert_membership(db_session, user.id, org.id, Role.VIEWER)


async def test_role_check_rejects_unknown_role(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    org = await insert_organization(db_session)

    with pytest.raises(IntegrityError, match="ck_memberships_role"):
        await db_session.execute(
            text(
                "INSERT INTO memberships (id, user_id, org_id, role) "
                "VALUES (gen_random_uuid(), :user_id, :org_id, 'admin')"
            ),
            {"user_id": user.id, "org_id": org.id},
        )


async def test_role_is_stored_as_its_lowercase_value(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    org = await insert_organization(db_session)
    await insert_membership(db_session, user.id, org.id, Role.VIEWER)

    stored = (await db_session.execute(text("SELECT role FROM memberships"))).scalar_one()

    assert stored == "viewer"


async def test_membership_wip_limit_defaults_to_3(db_session: AsyncSession) -> None:
    user = await insert_user(db_session)
    org = await insert_organization(db_session)
    await db_session.execute(
        text(
            "INSERT INTO memberships (id, user_id, org_id, role) "
            "VALUES (gen_random_uuid(), :user_id, :org_id, 'contributor')"
        ),
        {"user_id": user.id, "org_id": org.id},
    )

    membership = (
        await db_session.execute(select(Membership).where(memberships.c.user_id == user.id))
    ).scalar_one()

    assert membership.wip_limit == 3
    assert membership.role is Role.CONTRIBUTOR
    assert membership.created_at is not None


@pytest.mark.parametrize("limit", [0, 100])
async def test_wip_limit_check_rejects_a_limit_out_of_range(
    db_session: AsyncSession, limit: int
) -> None:
    user = await insert_user(db_session)
    org = await insert_organization(db_session)
    membership = await insert_membership(db_session, user.id, org.id)
    membership.wip_limit = limit

    with pytest.raises(IntegrityError, match="ck_memberships_wip_limit_range"):
        await db_session.flush()
