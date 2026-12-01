import uuid
from typing import Any

import pytest

from app.modules.projects.domain.project import Project
from app.modules.projects.features.rename_project import handler
from app.modules.projects.features.rename_project.handler import RenameProject
from app.modules.projects.features.rename_project.unit_of_work import RenameProjectUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import NotFound, PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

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


async def test_renames_the_project_and_keeps_its_key() -> None:
    org_id = uuid.uuid4()
    api, web = Project(org_id, "API", "Public API"), Project(org_id, "WEB", "Web")
    audit, actor = FakeAudit(), Actor(uuid.uuid4())
    uow = fake_uow(RenameProjectUnitOfWork, projects=FakeProjects(api, web), record_entry=audit)

    renamed = await handler.handle(RenameProject(org_id, "API", "Partner API"), actor, uow)

    assert renamed is api
    assert (api.key, api.name) == ("API", "Partner API")
    assert web.name == "Web"
    assert audit.entries == [
        {
            "org_id": org_id,
            "actor_id": actor.user_id,
            "action": "project.renamed",
            "entity_type": "project",
            "entity_id": api.id,
            "changes": {
                "key": "API",
                "before": {"name": "Public API"},
                "after": {"name": "Partner API"},
            },
        }
    ]


async def test_renaming_to_the_same_name_records_nothing() -> None:
    org_id = uuid.uuid4()
    audit = FakeAudit()
    uow = fake_uow(
        RenameProjectUnitOfWork,
        projects=FakeProjects(Project(org_id, "API", "Public API")),
        record_entry=audit,
    )

    await handler.handle(RenameProject(org_id, "API", "Public API"), Actor(uuid.uuid4()), uow)

    assert audit.entries == []


async def test_unknown_key_is_not_found() -> None:
    audit = FakeAudit()
    uow = fake_uow(RenameProjectUnitOfWork, projects=FakeProjects(), record_entry=audit)

    with pytest.raises(NotFound):
        await handler.handle(RenameProject(uuid.uuid4(), "API", "New"), Actor(uuid.uuid4()), uow)

    assert audit.entries == []


async def test_same_key_in_another_org_is_not_found_and_untouched() -> None:
    other = Project(uuid.uuid4(), "API", "Elsewhere")
    audit = FakeAudit()
    uow = fake_uow(RenameProjectUnitOfWork, projects=FakeProjects(other), record_entry=audit)

    with pytest.raises(NotFound):
        await handler.handle(RenameProject(uuid.uuid4(), "API", "New"), Actor(uuid.uuid4()), uow)

    assert audit.entries == []

    assert other.name == "Elsewhere"


@pytest.fixture
def authorized(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch, handler)


async def test_denied_actor_is_rejected_before_anything_else(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    org_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    spy = stub_authorize(monkeypatch, handler, PermissionDenied())
    uow = fake_uow(RenameProjectUnitOfWork)  # no fakes: any repository access would fail

    with pytest.raises(PermissionDenied):
        await handler.handle(RenameProject(org_id, "API", "New"), actor, uow)

    assert spy.calls == [(actor, Action.PROJECT_WRITE, org_id)]
