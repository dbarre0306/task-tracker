import pytest

from app.shared.domain.errors import DomainValidationError
from app.shared.domain.values import Email


def test_email_normalizes() -> None:
    assert Email.parse(" Alice@Example.COM ").value == "alice@example.com"


@pytest.mark.parametrize("raw", ["nope", "@x.com", "a@", "a@b@c"])
def test_email_rejects_invalid(raw: str) -> None:
    with pytest.raises(DomainValidationError) as exc:
        Email.parse(raw)
    assert exc.value.code == "invalid_email"
