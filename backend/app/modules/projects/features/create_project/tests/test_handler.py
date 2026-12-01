import uuid
from typing import Any

from app.modules.projects.domain.project import Project
from app.modules.projects.features.create_project import handler
from app.modules.projects.features.create_project.handler import CreateProject
from app.modules.projects.features.create_project.unit_of_work import CreateProjectUnitOfWork
from app.shared.actor import Actor
from tests.helpers.uow import fake_uow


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
