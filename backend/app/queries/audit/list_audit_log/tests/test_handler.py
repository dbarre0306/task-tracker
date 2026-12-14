import uuid
from datetime import UTC, datetime

import pytest

from app.queries.audit.list_audit_log import handler
from app.queries.audit.list_audit_log.handler import ListAuditLog
from app.queries.audit.list_audit_log.model import (
    AuditActor,
    AuditFilter,
    AuditItem,
    EntityType,
)
from app.queries.audit.list_audit_log.unit_of_work import ListAuditLogUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import PermissionDenied
from app.shared.domain.permissions import Action, Role
from tests.helpers.authz import authorize_as, stub_authorize
from tests.helpers.uow import fake_uow

TEAM_ID = uuid.uuid4()
ITEM = AuditItem(
    id=uuid.uuid4(),
    action="task.updated",
    entity_type="task",
    entity_id=uuid.uuid4(),
    actor=AuditActor(uuid.uuid4(), "Ada"),
    changes={"key": "API-1", "before": {"title": "a"}, "after": {"title": "b"}},
    created_at=datetime(2026, 12, 13, 9, 0, tzinfo=UTC),
)


class FakeEntries:
    def __init__(self) -> None:
        self.asked: list[tuple[AuditFilter, int, str | None]] = []

    async def page(
        self, where: AuditFilter, *, limit: int, cursor: str | None
    ) -> tuple[list[AuditItem], str]:
        self.asked.append((where, limit, cursor))
        return [ITEM], "next"


async def test_owner_gets_a_filtered_page(monkeypatch: pytest.MonkeyPatch) -> None:
    spy = stub_authorize(monkeypatch)
    actor, entries, someone = Actor(uuid.uuid4()), FakeEntries(), uuid.uuid4()
    uow = fake_uow(ListAuditLogUnitOfWork, entries=entries)
    cmd = ListAuditLog(TEAM_ID, EntityType.TASK, someone, "abc", 25)

    page = await handler.handle(cmd, actor, uow)

    assert spy.calls == [(actor, Action.TEAM_MANAGE, TEAM_ID)]
    assert (page.entries, page.next_cursor) == ([ITEM], "next")
    assert entries.asked == [(AuditFilter(TEAM_ID, EntityType.TASK, someone), 25, "abc")]


async def test_an_empty_cursor_asks_for_the_first_page(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)
    entries = FakeEntries()
    uow = fake_uow(ListAuditLogUnitOfWork, entries=entries)

    await handler.handle(ListAuditLog(TEAM_ID, None, None, "", 25), Actor(uuid.uuid4()), uow)

    assert entries.asked == [(AuditFilter(TEAM_ID), 25, None)]


@pytest.mark.parametrize("role", [Role.CONTRIBUTOR, Role.VIEWER])
async def test_only_owners_may_read_the_audit_log(role: Role) -> None:
    entries = FakeEntries()
    uow = fake_uow(ListAuditLogUnitOfWork, entries=entries, authorize=authorize_as(role))

    with pytest.raises(PermissionDenied):
        await handler.handle(ListAuditLog(TEAM_ID, None, None, "", 25), Actor(uuid.uuid4()), uow)

    assert entries.asked == []
