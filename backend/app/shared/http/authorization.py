"""Org-scoped authorization: resolve the caller's membership and check the role matrix."""

import uuid
from typing import Protocol

from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action, Role


class HasRole(Protocol):
    @property
    def role(self) -> Role: ...


class MembershipsLookup(Protocol):
    async def get(self, user_id: uuid.UUID, org_id: uuid.UUID) -> HasRole | None: ...


class HasMemberships(Protocol):
    @property
    def memberships(self) -> MembershipsLookup: ...


async def authorize(
    uow: HasMemberships, actor: Actor, action: Action, *, org_id: uuid.UUID
) -> HasRole:
    """Return the caller's membership in `org_id` if their role may perform `action`.

    Non-members get `NotFound`, identical for a missing org, so existence isn't leaked.
    """
    membership = await uow.memberships.get(actor.user_id, org_id)
    if membership is None:
        raise NotFound("organization")
    if not membership.role.can(action):
        raise PermissionDenied()
    return membership
