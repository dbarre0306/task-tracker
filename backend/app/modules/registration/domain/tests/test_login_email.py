import itertools

import pytest

from app.modules.registration.domain.login_email import login_email, numbered_emails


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


def test_numbered_emails_start_with_the_address_then_count_from_two() -> None:
    assert list(itertools.islice(numbered_emails("jsmith@blueharbor.test"), 3)) == [
        "jsmith@blueharbor.test",
        "jsmith2@blueharbor.test",
        "jsmith3@blueharbor.test",
    ]
