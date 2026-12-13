import pytest

from app.modules.registration.domain.login_email import login_email


@pytest.mark.parametrize(
    ("full_name", "expected"),
    [
        ("Dana Barre", "dbarre@blueharbor.test"),
        ("  dana   BARRE ", "dbarre@blueharbor.test"),
        ("Inès Moreau", "imoreau@blueharbor.test"),
        ("Mary Ann O'Brien-Smith", "mobriensmith@blueharbor.test"),
        ("Cher", "cher@blueharbor.test"),
        ("李明", "user@blueharbor.test"),
    ],
)
def test_first_initial_and_last_name_at_the_workspace(full_name: str, expected: str) -> None:
    assert login_email(full_name, "blueharbor") == expected
