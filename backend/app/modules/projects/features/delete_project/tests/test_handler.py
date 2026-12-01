import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from app.modules.projects.domain.project import Project
from app.modules.projects.features.delete_project import handler
from app.modules.projects.features.delete_project.handler import DeleteProject
from app.modules.projects.features.delete_project.unit_of_work import DeleteProjectUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)

pytestmark = pytest.mark.usefixtures("authorized")


class FakeProjects:
    def __init__(self, *projects: Project) -> None:
        self.projects = list(projects)

    async def get_by_key(self, org_id: uuid.UUID, key: str) -> Project | None:
        return next((p for p in self.projects if (p.org_id, p.key) == (org_id, key)), None)


class FakeAudit:
    def __init__(self) -> None:
        self.entries: list[dict[str, Any]] = []

    async def __call__(self, **entry: Any) -> None:
        self.entries.append(entry)


async def test_marks_the_project_deleted_and_leaves_the_others() -> None:
    org_id = uuid.uuid4()
    api, web = Project(org_id, "API", "Public API"), Project(org_id, "WEB", "Web")
    audit, actor = FakeAudit(), Actor(uuid.uuid4())
    uow = fake_uow(DeleteProjectUnitOfWork, projects=FakeProjects(api, web), record_entry=audit)

    await handler.handle(DeleteProject(org_id, "API", NOW), actor, uow)

    assert api.deleted_at == NOW
    assert web.deleted_at is None
    assert audit.entries == [
        {
            "org_id": org_id,
            "actor_id": actor.user_id,
            "action": "project.deleted",
            "entity_type": "project",
            "entity_id": api.id,
            "changes": {"before": {"key": "API", "name": "Public API"}},
        }
    ]


async def test_unknown_key_is_not_found() -> None:
    audit = FakeAudit()
    uow = fake_uow(DeleteProjectUnitOfWork, projects=FakeProjects(), record_entry=audit)

    with pytest.raises(NotFound):
        await handler.handle(DeleteProject(uuid.uuid4(), "API", NOW), Actor(uuid.uuid4()), uow)

    assert audit.entries == []


async def test_same_key_in_another_org_is_not_found_and_untouched() -> None:
    other = Project(uuid.uuid4(), "API", "Elsewhere")
    audit = FakeAudit()
    uow = fake_uow(DeleteProjectUnitOfWork, projects=FakeProjects(other), record_entry=audit)

    with pytest.raises(NotFound):
        await handler.handle(DeleteProject(uuid.uuid4(), "API", NOW), Actor(uuid.uuid4()), uow)

    assert audit.entries == []

    assert other.deleted_at is None


@pytest.fixture
def authorized(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch, handler)


async def test_denied_actor_is_rejected_before_anything_else(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    org_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    spy = stub_authorize(monkeypatch, handler, PermissionDenied())
    uow = fake_uow(DeleteProjectUnitOfWork)  # no fakes: any repository access would fail

    with pytest.raises(PermissionDenied):
        await handler.handle(DeleteProject(org_id, "API", NOW), actor, uow)

    assert spy.calls == [(actor, Action.PROJECT_DELETE, org_id)]
