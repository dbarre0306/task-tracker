import pytest

from app.modules.workspaces.domain.workspace import is_usable_slug, workspace_slug


@pytest.mark.parametrize(
    ("name", "slug"),
    [
        ("Blue Harbor", "blueharbor"),
        ("  blue   HARBOR ", "blueharbor"),
        ("BlueHarbor", "blueharbor"),
        ("Café Noir", "cafenoir"),
        ("R&D Lab 2", "rdlab2"),
    ],
)
def test_names_that_read_the_same_share_a_slug(name: str, slug: str) -> None:
    assert workspace_slug(name) == slug


def test_slug_needs_three_letters_or_digits() -> None:
    assert not is_usable_slug(workspace_slug("a-b"))
    assert is_usable_slug(workspace_slug("a-b-c"))
