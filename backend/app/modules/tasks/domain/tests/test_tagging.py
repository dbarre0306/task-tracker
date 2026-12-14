import uuid

from app.modules.tasks.domain.tagging import TagInfo, inactive_tags_added, unknown_tag_ids

A, B, C = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()


def test_ids_the_team_has_no_tag_for_are_unknown() -> None:
    found = [TagInfo(A, True)]

    assert unknown_tag_ids(frozenset({A, B}), found) == {B}
    assert unknown_tag_ids(frozenset({A}), found) == set()


def test_an_inactive_tag_may_stay_but_not_be_added() -> None:
    found = [TagInfo(A, False), TagInfo(B, False), TagInfo(C, True)]

    assert inactive_tags_added(frozenset({A}), found) == {B}
    assert inactive_tags_added(frozenset({A, B}), found) == set()
