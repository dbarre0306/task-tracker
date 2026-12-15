"""Test-only database helpers that may reach into any module's entities."""

import uuid
from datetime import datetime

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.comments.domain.comment import Comment
from app.modules.projects.domain.project import Project
from app.modules.tags.domain.tag import Tag, TagColor
from app.modules.tasks.domain.task import Task
from app.modules.tasks.persistence.tables import task_tags
from app.modules.teams.domain.membership import Membership
from app.modules.teams.domain.team import Team
from app.modules.users.domain.user import User
from app.modules.webhooks.domain.webhook import Webhook
from app.modules.workspaces.domain.workspace import Workspace
from app.shared.domain.permissions import Role
from tests.helpers.factories import make_membership, make_team, make_user


async def insert_workspace(session: AsyncSession, name: str | None = None) -> Workspace:
    """Add a workspace other than the test database's "Test" one and flush it."""
    slug = uuid.uuid4().hex[:12]
    workspace = Workspace(name=name or slug, slug=slug)
    session.add(workspace)
    await session.flush()
    return workspace


async def insert_user(session: AsyncSession, email: str | None = None, **overrides: object) -> User:
    """Add a user and flush it so rows that reference it can follow."""
    user = make_user(email, **overrides)
    session.add(user)
    await session.flush()
    return user


async def insert_team(session: AsyncSession, **overrides: object) -> Team:
    team = make_team(**overrides)
    session.add(team)
    await session.flush()
    return team


async def insert_membership(
    session: AsyncSession, user_id: uuid.UUID, team_id: uuid.UUID, role: Role = Role.OWNER
) -> Membership:
    membership = make_membership(user_id, team_id, role)
    session.add(membership)
    await session.flush()
    return membership


async def insert_webhook(
    session: AsyncSession,
    team_id: uuid.UUID,
    events: list[str],
    is_active: bool = True,
    **overrides: object,
) -> Webhook:
    url = "https://example.test/hook"
    hook = Webhook(team_id, url, "s3cret", events, is_active, **overrides)  # type: ignore[arg-type]
    session.add(hook)
    await session.flush()
    return hook


async def insert_project(
    session: AsyncSession, team_id: uuid.UUID, key: str = "API", name: str = "Public API"
) -> Project:
    project = Project(team_id, key, name)
    session.add(project)
    await session.flush()
    return project


async def insert_tag(
    session: AsyncSession,
    team_id: uuid.UUID,
    name: str = "Bug",
    color: TagColor = TagColor.RED,
    *,
    is_active: bool = True,
) -> Tag:
    tag = Tag(team_id, name, color)
    tag.is_active = is_active
    session.add(tag)
    await session.flush()
    return tag


async def insert_task(
    session: AsyncSession,
    project_id: uuid.UUID,
    reporter_id: uuid.UUID,
    number: int,
    **overrides: object,
) -> Task:
    title = str(overrides.pop("title", f"Task {number}"))
    task = Task(project_id, "API", number, title, reporter_id, **overrides)  # type: ignore[arg-type]
    session.add(task)
    await session.flush()
    return task


async def tag_task(session: AsyncSession, task_id: uuid.UUID, *tag_ids: uuid.UUID) -> None:
    """Put the tags on the task (rows only: no version bump, audit or event)."""
    await session.execute(insert(task_tags), [{"task_id": task_id, "tag_id": t} for t in tag_ids])


async def insert_comment(
    session: AsyncSession,
    task_id: uuid.UUID,
    author_id: uuid.UUID,
    body: str,
    created_at: datetime,
    *,
    deleted_at: datetime | None = None,
) -> Comment:
    comment = Comment(task_id, author_id, body, created_at=created_at)
    comment.deleted_at = deleted_at
    session.add(comment)
    await session.flush()
    return comment
