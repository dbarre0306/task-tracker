import uuid
from collections.abc import Mapping

from app.modules.auth.features.create_password_credential.local_endpoint import (
    create_password_credentials,
)
from app.modules.projects.features.create_project.local_endpoint import create_project
from app.modules.registration.domain.sample_workspace import PlannedTask, SampleTag
from app.modules.tags.features.create_sample_tags.local_endpoint import (
    SampleTagDTO,
    create_sample_tags,
)
from app.modules.tasks.features.create_sample_tasks.local_endpoint import (
    SampleTaskDTO,
    create_sample_tasks,
)
from app.modules.teams.features.add_member.local_endpoint import add_member
from app.modules.teams.features.create_team.local_endpoint import create_team
from app.modules.users.features.create_user.local_endpoint import create_user
from app.modules.users.features.get_user_by_email.local_endpoint import (
    UserDTO,
    get_user_by_email,
)
from app.modules.workspaces.features.create_workspace.local_endpoint import (
    WorkspaceDTO,
    create_workspace,
)
from app.persistence.unit_of_work import UnitOfWork, uow_dependency
from app.shared.domain.permissions import Role


class RegisterUnitOfWork(UnitOfWork):
    """Registration owns no repositories: it only calls other modules' local endpoints."""

    async def create_workspace(self, name: str) -> WorkspaceDTO:
        return await create_workspace(self, name)

    async def get_user_by_email(self, email: str) -> UserDTO | None:
        return await get_user_by_email(self, email)

    async def create_user(self, email: str, full_name: str, workspace_id: uuid.UUID) -> UserDTO:
        return await create_user(self, email, full_name, workspace_id)

    async def create_password_credentials(
        self, logins: list[tuple[uuid.UUID, str]], password: str
    ) -> None:
        await create_password_credentials(self, logins, password)

    async def create_team(self, owner_id: uuid.UUID, name: str, slug: str) -> uuid.UUID:
        return await create_team(self, owner_id, name, slug)

    async def add_member(
        self, actor_id: uuid.UUID, team_id: uuid.UUID, user_id: uuid.UUID, role: Role
    ) -> None:
        await add_member(self, actor_id, team_id, user_id, role)

    async def create_project(
        self, actor_id: uuid.UUID, team_id: uuid.UUID, name: str, key: str
    ) -> uuid.UUID:
        return await create_project(self, actor_id, team_id, name, key)

    async def create_sample_tags(
        self, actor_id: uuid.UUID, team_id: uuid.UUID, tags: list[SampleTag]
    ) -> dict[str, uuid.UUID]:
        """Create the team's sample tags; return their ids by name."""
        dtos = [SampleTagDTO.model_validate(tag, from_attributes=True) for tag in tags]
        created = await create_sample_tags(self, actor_id, team_id, dtos)
        return {tag.name: tag.id for tag in created}

    async def create_sample_tasks(
        self,
        actor_id: uuid.UUID,
        project_id: uuid.UUID,
        tasks: list[PlannedTask],
        tag_ids: Mapping[str, uuid.UUID],
    ) -> None:
        """Create the project's sample tasks, each with the team's tags named in its plan."""
        dtos = [
            SampleTaskDTO.model_validate(
                {
                    **vars(task),
                    "tag_ids": frozenset(tag_ids[name] for name in task.tags),
                }
            )
            for task in tasks
        ]
        await create_sample_tasks(self, actor_id, project_id, dtos)


get_uow = uow_dependency(RegisterUnitOfWork)
