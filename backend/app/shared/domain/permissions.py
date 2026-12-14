"""The role matrix: which roles may perform which actions. Pure Python, no framework."""

from enum import StrEnum


class Action(StrEnum):
    TEAM_READ = "team:read"
    TASK_WRITE = "task:write"
    COMMENT_WRITE = "comment:write"  # every member may comment, viewers included
    COMMENT_DELETE_ANY = "comment:delete_any"  # owners may delete anyone's comment
    PROJECT_WRITE = "project:write"
    TAG_WRITE = "tag:write"  # owners curate the team's tags; everyone may apply them
    PROJECT_DELETE = "project:delete"
    TASK_VIEW_DELETED = "task:view_deleted"
    TEAM_MANAGE = "team:manage"  # members, webhooks, audit log


class Role(StrEnum):
    OWNER = "owner"
    CONTRIBUTOR = "contributor"
    VIEWER = "viewer"

    def can(self, action: Action) -> bool:
        return action in _ALLOWED[self]


_VIEWER = frozenset({Action.TEAM_READ, Action.COMMENT_WRITE})
_CONTRIBUTOR = _VIEWER | {Action.TASK_WRITE, Action.PROJECT_WRITE}

_ALLOWED: dict[Role, frozenset[Action]] = {
    Role.VIEWER: _VIEWER,
    Role.CONTRIBUTOR: frozenset(_CONTRIBUTOR),
    Role.OWNER: frozenset(Action),
}
