"""The role matrix: which roles may perform which actions. Pure Python, no framework."""

from enum import StrEnum


class Action(StrEnum):
    ORG_READ = "org:read"
    TASK_WRITE = "task:write"
    COMMENT_WRITE = "comment:write"
    PROJECT_WRITE = "project:write"
    PROJECT_DELETE = "project:delete"
    ORG_MANAGE = "org:manage"  # members, webhooks, audit log


class Role(StrEnum):
    OWNER = "owner"
    MEMBER = "member"
    VIEWER = "viewer"

    def can(self, action: Action) -> bool:
        return action in _ALLOWED[self]


_VIEWER = frozenset({Action.ORG_READ})
_MEMBER = _VIEWER | {Action.TASK_WRITE, Action.COMMENT_WRITE, Action.PROJECT_WRITE}

_ALLOWED: dict[Role, frozenset[Action]] = {
    Role.VIEWER: _VIEWER,
    Role.MEMBER: frozenset(_MEMBER),
    Role.OWNER: frozenset(Action),
}
