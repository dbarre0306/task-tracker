"""Every name and title a request sets refuses swear words and slurs."""

import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from pydantic import ValidationError

from app.modules.projects.features.create_project.schemas import ProjectsCreateRequest
from app.modules.projects.features.rename_project.schemas import ProjectsRenameRequest
from app.modules.registration.features.create_person.schemas import UsersCreateRequest
from app.modules.registration.features.register.schemas import AuthRegisterRequest
from app.modules.tags.features.create_tag.schemas import TagsCreateRequest
from app.modules.tags.features.update_tag.schemas import TagsUpdateRequest
from app.modules.tasks.features.create_task.schemas import TasksCreateRequest
from app.modules.tasks.features.update_task.schemas import TasksUpdateRequest
from app.modules.teams.features.create_team.schemas import TeamsCreateRequest
from app.shared.http.polite import OFFENSIVE_LANGUAGE
from app.shared.http.rpc import RpcRequest

ID = str(uuid.uuid4())

# Each request with a valid body, the field to try and an offensive value fitting its format.
CASES: list[tuple[type[RpcRequest], dict[str, Any], str, str]] = [
    (
        AuthRegisterRequest,
        {"full_name": "Dana Barre", "workspace_name": "Blue Harbor", "password": "s3cretpass"},
        "full_name",
        "Shitty Name",
    ),
    (
        AuthRegisterRequest,
        {"full_name": "Dana Barre", "workspace_name": "Blue Harbor", "password": "s3cretpass"},
        "workspace_name",
        "Fuck Inc",
    ),
    (UsersCreateRequest, {"full_name": "Sam Lee"}, "full_name", "Sam Fuck"),
    (TeamsCreateRequest, {"name": "Platform", "slug": "platform"}, "name", "Bullshit crew"),
    (TeamsCreateRequest, {"name": "Platform", "slug": "platform"}, "slug", "fuck-team"),
    (ProjectsCreateRequest, {"team_id": ID, "name": "API", "key": "API"}, "name", "F*ck it"),
    (ProjectsCreateRequest, {"team_id": ID, "name": "API", "key": "API"}, "key", "FUCK"),
    (ProjectsRenameRequest, {"team_id": ID, "key": "API", "name": "API"}, "name", "sh1t"),
    (TagsCreateRequest, {"team_id": ID, "name": "Bug", "color": "gray"}, "name", "asshole"),
    (TagsUpdateRequest, {"tag_id": ID, "name": "Bug"}, "name", "bitches"),
    (TasksCreateRequest, {"project_id": ID, "title": "Fix login"}, "title", "Fix this shit"),
    (TasksUpdateRequest, {"task_id": ID, "version": 1, "title": "Fix"}, "title", "Fuuuck"),
]


@pytest.mark.parametrize(("model", "body", "field", "value"), CASES)
def test_offensive_language_is_refused(
    model: type[RpcRequest], body: dict[str, Any], field: str, value: str
) -> None:
    model.model_validate(body)  # the body is valid as it is
    with pytest.raises(ValidationError) as caught:
        model.model_validate({**body, field: value})
    [error] = caught.value.errors()
    assert error["type"] == "offensive_language"
    assert error["loc"][0] == field
    assert error["msg"] == OFFENSIVE_LANGUAGE


@pytest.mark.db
async def test_register_names_the_offending_field(db_client: AsyncClient) -> None:
    body = {"full_name": "Dana Barre", "workspace_name": "Fuck Inc", "password": "s3cretpass"}
    r = await db_client.post("/api/auth.register", json=body)
    assert r.status_code == 422
    assert r.json()["error"] == "invalid_arguments"
    assert r.json()["details"]["fields"] == [
        {"field": "workspace_name", "message": OFFENSIVE_LANGUAGE}
    ]
