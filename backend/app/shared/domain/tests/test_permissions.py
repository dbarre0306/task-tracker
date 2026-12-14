import pytest

from app.shared.domain.permissions import Action, Role

VIEWER_ACTIONS = {Action.TEAM_READ, Action.COMMENT_WRITE}
CONTRIBUTOR_ACTIONS = VIEWER_ACTIONS | {Action.TASK_WRITE, Action.PROJECT_WRITE}
OWNER_ACTIONS = set(Action)

ALLOWED = {
    Role.VIEWER: VIEWER_ACTIONS,
    Role.CONTRIBUTOR: CONTRIBUTOR_ACTIONS,
    Role.OWNER: OWNER_ACTIONS,
}


@pytest.mark.parametrize("role", list(Role))
@pytest.mark.parametrize("action", list(Action))
def test_role_matrix(role: Role, action: Action) -> None:
    assert role.can(action) is (action in ALLOWED[role])


def test_member_cannot_delete_projects_or_manage_team() -> None:
    assert not Role.CONTRIBUTOR.can(Action.PROJECT_DELETE)
    assert not Role.CONTRIBUTOR.can(Action.TEAM_MANAGE)


def test_only_owners_create_and_edit_tags() -> None:
    assert Role.OWNER.can(Action.TAG_WRITE)
    assert not Role.CONTRIBUTOR.can(Action.TAG_WRITE)
    assert not Role.VIEWER.can(Action.TAG_WRITE)


def test_every_role_may_comment() -> None:
    assert all(role.can(Action.COMMENT_WRITE) for role in Role)


def test_only_owners_delete_other_peoples_comments() -> None:
    assert Role.OWNER.can(Action.COMMENT_DELETE_ANY)
    assert not Role.CONTRIBUTOR.can(Action.COMMENT_DELETE_ANY)
    assert not Role.VIEWER.can(Action.COMMENT_DELETE_ANY)


def test_only_owners_see_deleted_tasks() -> None:
    assert Role.OWNER.can(Action.TASK_VIEW_DELETED)
    assert not Role.CONTRIBUTOR.can(Action.TASK_VIEW_DELETED)
    assert not Role.VIEWER.can(Action.TASK_VIEW_DELETED)


def test_role_values_are_stored_names() -> None:
    assert [r.value for r in Role] == ["owner", "contributor", "viewer"]
