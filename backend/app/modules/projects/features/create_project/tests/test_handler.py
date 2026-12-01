import uuid
from typing import Any

import pytest

from app.modules.projects.domain.project import Project
from app.modules.projects.features.create_project import handler
from app.modules.projects.features.create_project.handler import CreateProject
from app.modules.projects.features.create_project.unit_of_work import CreateProjectUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

pytestmark = pytest.mark.usefixtures("authorized")


class FakeProjects:
    def __init__(self) -> None:
        self.added: list[Project] = []

    async def add(self, project: Project) -> None:
        self.added.append(project)


class FakeAudit:
    def __init__(self) -> None:
        self.entries: list[dict[str, Any]] = []

    async def __call__(self, **entry: Any) -> None:
        self.entries.append(entry)


async def test_creates_the_project_in_the_org() -> None:
    org_id = uuid.uuid4()
    projects, audit, actor = FakeProjects(), FakeAudit(), Actor(uuid.uuid4())
    uow = fake_uow(CreateProjectUnitOfWork, projects=projects, record_entry=audit)

    project = await handler.handle(CreateProject(org_id, "Public API", "API"), actor, uow)

    assert projects.added == [project]
    assert (project.org_id, project.key, project.name) == (org_id, "API", "Public API")
    assert audit.entries == [
        {
            "org_id": org_id,
            "actor_id": actor.user_id,
            "action": "project.created",
            "entity_type": "project",
            "entity_id": project.id,
            "changes": {"after": {"key": "API", "name": "Public API"}},
        }
    ]


@pytest.fixture
def authorized(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch, handler)


async def test_denied_actor_is_rejected_before_anything_else(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    org_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    spy = stub_authorize(monkeypatch, handler, PermissionDenied())
    uow = fake_uow(CreateProjectUnitOfWork)  # no fakes: any repository access would fail

    with pytest.raises(PermissionDenied):
        await handler.handle(CreateProject(org_id, "Api", "API"), actor, uow)

    assert spy.calls == [(actor, Action.PROJECT_WRITE, org_id)]
